from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.donor import DonorProfile
from app.models.emergency import EmergencyRequest, RequestEvent
from app.models.hospital import HospitalProfile
from app.models.notification import Notification
from app.models.user import User, utcnow
from app.services.alert_service import dispatch_request_alerts
from app.services.notification_service import notify_user
from app.services.settings_service import get_escalation_minutes
from app.utils.geo import haversine_km

MAX_ESCALATION_LEVEL = 3
ESCALATION_STEPS = {
    1: (10.0, "10 km radius"),
    2: (25.0, "25 km radius"),
    3: (50.0, "50 km & whole city"),
}
ACCEPTED_RESPONSE_STATUSES = {"accepted", "contacted", "donation_confirmed"}


def _already_notified_donor_ids(db: Session, request_id: int) -> set[int]:
    rows = (
        db.query(Notification.user_id)
        .filter(
            Notification.request_id == request_id,
            Notification.type.in_(["emergency_request", "request_escalation"]),
        )
        .all()
    )
    return {row[0] for row in rows}


def _find_newly_matched_donors(
    db: Session,
    req: EmergencyRequest,
    hospital_profile: HospitalProfile | None,
    radius_km: float,
    include_whole_city: bool,
) -> list[User]:
    responded_ids = {resp.donor_id for resp in req.responses}
    notified_ids = _already_notified_donor_ids(db, req.id)
    excluded_ids = responded_ids | notified_ids | {req.hospital_id}

    candidates = (
        db.query(User, DonorProfile)
        .join(DonorProfile, DonorProfile.user_id == User.id)
        .filter(
            User.role == "donor",
            User.status == "active",
            DonorProfile.available.is_(True),
            DonorProfile.blood_group == req.blood_group,
        )
        .all()
    )

    hosp_lat = hospital_profile.lat if hospital_profile else None
    hosp_lng = hospital_profile.lng if hospital_profile else None
    has_hosp_coords = hosp_lat is not None and hosp_lng is not None
    req_city = req.city.strip().lower()

    matched: list[User] = []
    for donor_user, donor_profile in candidates:
        if donor_user.id in excluded_ids:
            continue
        in_city = donor_profile.city.strip().lower() == req_city
        if has_hosp_coords and donor_profile.lat is not None and donor_profile.lng is not None:
            dist = haversine_km(hosp_lat, hosp_lng, donor_profile.lat, donor_profile.lng)
            if dist is not None and dist <= radius_km:
                matched.append(donor_user)
                continue
        if (include_whole_city or not has_hosp_coords) and in_city:
            matched.append(donor_user)
    return matched


def run_escalation_check(
    db: Session,
    *,
    force: bool = False,
    now: datetime | None = None,
) -> dict:
    """Check Critical open requests without accepted donors and escalate up to 3 levels."""
    current_time = now or utcnow()
    escalation_minutes = get_escalation_minutes(db)
    cutoff = timedelta(minutes=escalation_minutes)

    candidates = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses))
        .filter(
            EmergencyRequest.urgency == "critical",
            EmergencyRequest.status.in_(["open", "responses_received"]),
            EmergencyRequest.escalation_level < MAX_ESCALATION_LEVEL,
        )
        .order_by(EmergencyRequest.created_at.asc())
        .all()
    )

    admins = db.query(User).filter(User.role == "admin", User.status == "active").all()
    escalated_ids: list[int] = []
    newly_notified_total = 0

    for req in candidates:
        has_accepted = any(r.status in ACCEPTED_RESPONSE_STATUSES for r in req.responses)
        if has_accepted:
            continue

        base_time = req.last_escalated_at or req.created_at
        if not force and (current_time - base_time) < cutoff:
            continue

        next_level = req.escalation_level + 1
        radius_km, step_label = ESCALATION_STEPS.get(next_level, (50.0, "whole city"))
        include_whole_city = next_level >= MAX_ESCALATION_LEVEL
        hospital_profile = (
            db.query(HospitalProfile).filter(HospitalProfile.user_id == req.hospital_id).first()
        )
        hospital_name = hospital_profile.hospital_name if hospital_profile else "Hospital"

        new_donors = _find_newly_matched_donors(
            db, req, hospital_profile, radius_km, include_whole_city
        )
        for donor in new_donors:
            if donor.donor_profile is None or donor.donor_profile.alert_in_app:
                created = notify_user(
                    db,
                    donor.id,
                    "request_escalation",
                    f"Escalated critical {req.blood_group} request in {req.city}",
                    f"{hospital_name} in {req.city} needs {req.blood_group} blood (critical, escalation level {next_level}): '{req.title}'.",
                    f"/donor/requests/{req.id}",
                    request_id=req.id,
                    urgency=req.urgency,
                    event_key=f"esc_donor:{req.id}:{donor.id}",
                    actor_id=req.hospital_id,
                    message_key="notif.request_escalation_donor",
                    message_params={
                        "blood_group": req.blood_group,
                        "city": req.city,
                        "hospital": hospital_name,
                        "level": next_level,
                        "title": req.title,
                    },
                )
                if created is not None:
                    newly_notified_total += 1
            else:
                newly_notified_total += 1
            dispatch_request_alerts(db, donor, req, hospital_name)

        notify_user(
            db,
            req.hospital_id,
            "request_escalation",
            f"Request escalated to level {next_level}",
            f"Critical request '{req.title}' had no accepted donor and escalated to level {next_level} ({step_label}).",
            f"/hospital/requests/{req.id}",
            request_id=req.id,
            urgency=req.urgency,
            event_key=f"esc_hosp:{req.id}:lvl{next_level}",
        )

        for admin in admins:
            notify_user(
                db,
                admin.id,
                "request_escalation",
                f"Critical request escalated (level {next_level})",
                f"'{req.title}' ({hospital_name}, {req.city}) escalated to level {next_level} ({step_label}).",
                "/admin/requests",
                request_id=req.id,
                urgency=req.urgency,
                event_key=f"esc_admin:{req.id}:lvl{next_level}",
            )

        req.escalation_level = next_level
        req.last_escalated_at = current_time
        req.updated_at = current_time

        db.add(
            RequestEvent(
                request_id=req.id,
                actor_id=None,
                event_type="escalated",
                status_value=req.status,
                description=f"Escalated to level {next_level} ({step_label}).",
            )
        )
        escalated_ids.append(req.id)

    if escalated_ids:
        db.commit()

    return {
        "checked": len(candidates),
        "escalated_count": len(escalated_ids),
        "escalated_request_ids": escalated_ids,
        "newly_notified_donors": newly_notified_total,
    }
