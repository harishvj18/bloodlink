from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy import case, func
from sqlalchemy.orm import Session, joinedload

from app.models.donation import Certificate, DonationRecord
from app.models.donor import DonorProfile
from app.models.emergency import EmergencyRequest, RequestEvent, RequestResponse
from app.models.hospital import HospitalProfile
from app.models.location import DonorLocation
from app.models.outbox import OutboxMessage
from app.models.user import User, utcnow
from app.schemas.admin import AdminRequestStatusIn, AnnouncementIn
from app.schemas.hospital import DonationVerifyIn
from app.services.audit_service import log_audit
from app.services.donation_service import serialize_donation, verify_or_reject_donation
from app.services.notification_service import notify_user


def list_hospitals(db: Session) -> list[dict]:
    order = case(
        (HospitalProfile.verification_status == "pending", 0),
        (HospitalProfile.verification_status == "rejected", 1),
        else_=2,
    )
    rows = (
        db.query(HospitalProfile, User)
        .join(User, User.id == HospitalProfile.user_id)
        .order_by(order, HospitalProfile.id.desc())
        .all()
    )
    return [_hospital_out(profile, user) for profile, user in rows]


def verify_hospital(
    db: Session,
    admin_user: User,
    hospital_id: int,
    action: str,
    client_ip: str | None = None,
) -> dict:
    profile = db.get(HospitalProfile, hospital_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Hospital not found")
    old_status = profile.verification_status
    new_status = "verified" if action == "approve" else "rejected"
    profile.verification_status = new_status
    if old_status != new_status:
        notify_user(
            db,
            profile.user_id,
            "hospital_verification",
            f"Hospital verification {new_status}",
            (
                "Your hospital account is now verified. You can search donors and create emergency requests."
                if new_status == "verified"
                else "Your hospital verification was rejected. Please review your details or contact an administrator."
            ),
            "/hospital/verification",
            actor_id=admin_user.id,
            event_key=f"hosp_verif:{profile.id}:{new_status}",
            message_key="notif.hospital_verification",
            message_params={"status": new_status},
        )
    log_audit(
        db,
        actor_id=admin_user.id,
        action="hospital_verification",
        target_type="hospital",
        target_id=profile.id,
        ip=client_ip,
        detail=f"{profile.hospital_name}: {old_status} -> {new_status}",
    )
    db.commit()
    db.refresh(profile)
    user = db.get(User, profile.user_id)
    return _hospital_out(profile, user)


def stats(db: Session) -> dict:
    return {
        "donors": db.query(User).filter(User.role == "donor").count(),
        "hospitals": db.query(User).filter(User.role == "hospital").count(),
        "verified_hospitals": db.query(HospitalProfile).filter(HospitalProfile.verification_status == "verified").count(),
        "pending_hospitals": db.query(HospitalProfile).filter(HospitalProfile.verification_status == "pending").count(),
        "rejected_hospitals": db.query(HospitalProfile).filter(HospitalProfile.verification_status == "rejected").count(),
        "active_requests": db.query(EmergencyRequest)
        .filter(EmergencyRequest.status.in_(["open", "responses_received", "in_progress"]))
        .count(),
        "fulfilled_requests": db.query(EmergencyRequest).filter(EmergencyRequest.status == "fulfilled").count(),
        "cancelled_requests": db.query(EmergencyRequest).filter(EmergencyRequest.status == "cancelled").count(),
        "total_requests": db.query(EmergencyRequest).count(),
        "responses": db.query(RequestResponse).count(),
        "verified_donations": db.query(DonationRecord).filter(DonationRecord.verification_status == "verified").count(),
        "pending_donations": db.query(DonationRecord).filter(DonationRecord.verification_status == "pending").count(),
        "certificates_issued": db.query(Certificate).count(),
    }


def list_users(db: Session, role: str | None = None, status: str | None = None, q: str | None = None) -> list[dict]:
    query = db.query(User).options(joinedload(User.donor_profile), joinedload(User.hospital_profile))
    if role:
        query = query.filter(User.role == role)
    if status:
        query = query.filter(User.status == status)
    if q and q.strip():
        pattern = f"%{q.strip().lower()}%"
        query = query.filter(func.lower(User.name).like(pattern) | func.lower(User.email).like(pattern))
    users = query.order_by(User.created_at.desc(), User.id.desc()).all()
    items = []
    for u in users:
        detail = None
        if u.donor_profile:
            detail = f"{u.donor_profile.blood_group} · {u.donor_profile.city}"
        elif u.hospital_profile:
            detail = f"{u.hospital_profile.hospital_name} ({u.hospital_profile.verification_status})"
        items.append(
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "phone": u.phone,
                "role": u.role,
                "status": u.status,
                "created_at": u.created_at,
                "detail": detail,
            }
        )
    return items


def set_user_status(
    db: Session,
    admin_user: User,
    user_id: int,
    status: str,
    client_ip: str | None = None,
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == admin_user.id:
        raise HTTPException(status_code=400, detail="You cannot suspend or alter your own admin account status")
    old_status = user.status
    user.status = status
    log_audit(
        db,
        actor_id=admin_user.id,
        action="account_status_changed",
        target_type="user",
        target_id=user.id,
        ip=client_ip,
        detail=f"{user.email}: {old_status} -> {status}",
    )
    db.commit()
    db.refresh(user)
    detail = None
    if user.donor_profile:
        detail = f"{user.donor_profile.blood_group} · {user.donor_profile.city}"
    elif user.hospital_profile:
        detail = f"{user.hospital_profile.hospital_name} ({user.hospital_profile.verification_status})"
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "status": user.status,
        "created_at": user.created_at,
        "detail": detail,
    }


def list_all_requests(db: Session, status: str | None = None) -> list[dict]:
    query = (
        db.query(EmergencyRequest, HospitalProfile.hospital_name)
        .join(HospitalProfile, HospitalProfile.user_id == EmergencyRequest.hospital_id)
        .options(joinedload(EmergencyRequest.responses))
    )
    if status:
        query = query.filter(EmergencyRequest.status == status)
    rows = query.order_by(EmergencyRequest.created_at.desc()).all()
    seen = set()
    result = []
    for req, hospital_name in rows:
        if req.id in seen:
            continue
        seen.add(req.id)
        result.append(
            {
                "id": req.id,
                "title": req.title,
                "hospital_id": req.hospital_id,
                "hospital_name": hospital_name,
                "blood_group": req.blood_group,
                "units": req.units,
                "urgency": req.urgency,
                "city": req.city,
                "status": req.status,
                "escalation_level": req.escalation_level or 0,
                "last_escalated_at": req.last_escalated_at,
                "response_count": len(req.responses),
                "created_at": req.created_at,
            }
        )
    return result


def update_request_status(db: Session, admin_user: User, request_id: int, data: AdminRequestStatusIn) -> dict:
    req = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses))
        .filter(EmergencyRequest.id == request_id)
        .first()
    )
    if req is None:
        raise HTTPException(status_code=404, detail="Request not found")
    old = req.status
    req.status = data.status
    req.updated_at = utcnow()
    note_text = f" ({data.note.strip()})" if data.note and data.note.strip() else ""
    if old != data.status:
        db.add(
            RequestEvent(
                request_id=req.id,
                actor_id=admin_user.id,
                event_type="admin_status_change",
                status_value=data.status,
                description=f"Administrator changed status from {old} to {data.status}{note_text}.",
            )
        )
        notify_user(
            db,
            req.hospital_id,
            "request_status",
            f"Admin updated request: {data.status}",
            f"Administrator updated '{req.title}' to {data.status}{note_text}.",
            f"/hospital/requests/{req.id}",
            request_id=req.id,
            urgency=req.urgency,
            actor_id=admin_user.id,
            event_key=f"admin_req_status:{req.id}:{data.status}",
        )
        if data.status in ("in_progress", "fulfilled", "cancelled"):
            for resp in req.responses:
                notify_user(
                    db,
                    resp.donor_id,
                    "request_status",
                    f"Request status: {data.status.replace('_', ' ')}",
                    f"'{req.title}' status was updated to {data.status.replace('_', ' ')}.",
                    f"/donor/requests/{req.id}",
                    request_id=req.id,
                    urgency=req.urgency,
                    actor_id=admin_user.id,
                    event_key=f"req_status:{req.id}:{data.status}",
                )
    if data.status in ("fulfilled", "cancelled"):
        db.query(DonorLocation).filter(DonorLocation.request_id == req.id).delete(synchronize_session=False)
    db.commit()
    hospital = db.query(HospitalProfile).filter(HospitalProfile.user_id == req.hospital_id).first()
    return {
        "id": req.id,
        "title": req.title,
        "hospital_id": req.hospital_id,
        "hospital_name": hospital.hospital_name if hospital else "Hospital",
        "blood_group": req.blood_group,
        "units": req.units,
        "urgency": req.urgency,
        "city": req.city,
        "status": req.status,
        "escalation_level": req.escalation_level or 0,
        "last_escalated_at": req.last_escalated_at,
        "response_count": len(req.responses),
        "created_at": req.created_at,
    }


def list_all_donations(db: Session, status: str | None = None) -> list[dict]:
    query = db.query(DonationRecord).options(joinedload(DonationRecord.certificate))
    if status:
        query = query.filter(DonationRecord.verification_status == status)
    rows = query.order_by(DonationRecord.created_at.desc(), DonationRecord.id.desc()).all()
    return [serialize_donation(db, row) for row in rows]


def verify_donation(
    db: Session,
    admin_user: User,
    donation_id: int,
    data: DonationVerifyIn,
    client_ip: str | None = None,
) -> dict:
    donation = (
        db.query(DonationRecord)
        .options(joinedload(DonationRecord.certificate))
        .filter(DonationRecord.id == donation_id)
        .first()
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation record not found")
    old_status = donation.verification_status
    log_audit(
        db,
        actor_id=admin_user.id,
        action="donation_verification",
        target_type="donation",
        target_id=donation.id,
        ip=client_ip,
        detail=f"{donation.reference_code}: {old_status} -> {data.status}",
    )
    updated = verify_or_reject_donation(db, donation, admin_user, data.status, data.notes)
    return serialize_donation(db, updated)


def _group_counts(rows) -> list[dict]:
    return [{"label": str(label), "count": int(count)} for label, count in rows]


def analytics(db: Session) -> dict:
    blood_groups = (
        db.query(DonorProfile.blood_group, func.count(DonorProfile.id))
        .group_by(DonorProfile.blood_group)
        .order_by(func.count(DonorProfile.id).desc())
        .all()
    )
    req_status = (
        db.query(EmergencyRequest.status, func.count(EmergencyRequest.id))
        .group_by(EmergencyRequest.status)
        .all()
    )
    req_urgency = (
        db.query(EmergencyRequest.urgency, func.count(EmergencyRequest.id))
        .group_by(EmergencyRequest.urgency)
        .all()
    )
    req_blood_group = (
        db.query(EmergencyRequest.blood_group, func.count(EmergencyRequest.id))
        .group_by(EmergencyRequest.blood_group)
        .order_by(func.count(EmergencyRequest.id).desc())
        .all()
    )
    req_city = (
        db.query(EmergencyRequest.city, func.count(EmergencyRequest.id))
        .group_by(EmergencyRequest.city)
        .order_by(func.count(EmergencyRequest.id).desc())
        .all()
    )
    hosp_verif = (
        db.query(HospitalProfile.verification_status, func.count(HospitalProfile.id))
        .group_by(HospitalProfile.verification_status)
        .all()
    )
    don_status = (
        db.query(DonationRecord.verification_status, func.count(DonationRecord.id))
        .group_by(DonationRecord.verification_status)
        .all()
    )
    recent_events = (
        db.query(RequestEvent)
        .order_by(RequestEvent.created_at.desc(), RequestEvent.id.desc())
        .limit(12)
        .all()
    )

    all_requests = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses), joinedload(EmergencyRequest.events))
        .all()
    )
    first_response_mins: list[float] = []
    fulfilment_mins: list[float] = []
    fulfilled_count = 0

    today = date.today()
    start_day = today - timedelta(days=29)
    day_counts = {(start_day + timedelta(days=i)).isoformat(): 0 for i in range(30)}

    for req in all_requests:
        day_key = req.created_at.date().isoformat()
        if day_key in day_counts:
            day_counts[day_key] += 1

        if req.responses:
            earliest = min(r.created_at for r in req.responses)
            diff_min = max(0.0, (earliest - req.created_at).total_seconds() / 60.0)
            first_response_mins.append(diff_min)

        if req.status == "fulfilled":
            fulfilled_count += 1
            fulfilled_events = [
                ev.created_at for ev in req.events if ev.status_value == "fulfilled"
            ]
            end_ts = min(fulfilled_events) if fulfilled_events else (req.updated_at or req.created_at)
            fulfilment_mins.append(max(0.0, (end_ts - req.created_at).total_seconds() / 60.0))

    total_requests = len(all_requests)
    avg_first = (
        round(sum(first_response_mins) / len(first_response_mins), 1)
        if first_response_mins
        else None
    )
    avg_fulfil = (
        round(sum(fulfilment_mins) / len(fulfilment_mins), 1)
        if fulfilment_mins
        else None
    )
    fulfil_rate = round((fulfilled_count / total_requests) * 100.0, 1) if total_requests else 0.0

    # Heatmap points from hospital coordinates tied to requests
    heat_rows = (
        db.query(EmergencyRequest, HospitalProfile)
        .join(HospitalProfile, HospitalProfile.user_id == EmergencyRequest.hospital_id)
        .filter(HospitalProfile.lat.isnot(None), HospitalProfile.lng.isnot(None))
        .all()
    )
    heat_map: dict[tuple[float, float, str], dict] = {}
    for req, hosp in heat_rows:
        key = (round(hosp.lat, 4), round(hosp.lng, 4), req.city)
        if key not in heat_map:
            heat_map[key] = {
                "latitude": key[0],
                "longitude": key[1],
                "city": req.city,
                "count": 1,
                "blood_groups": {req.blood_group},
            }
        else:
            heat_map[key]["count"] += 1
            heat_map[key]["blood_groups"].add(req.blood_group)

    heatmap_points = [
        {
            "latitude": item["latitude"],
            "longitude": item["longitude"],
            "city": item["city"],
            "count": item["count"],
            "blood_groups": sorted(item["blood_groups"]),
        }
        for item in heat_map.values()
    ]

    includes_demo = (
        db.query(User).filter(User.email.like("%@bloodlink.demo")).first() is not None
        or db.query(DonationRecord).filter(DonationRecord.is_demo.is_(True)).first() is not None
    )

    return {
        "blood_group_distribution": _group_counts(blood_groups),
        "request_status_distribution": _group_counts(req_status),
        "request_urgency_distribution": _group_counts(req_urgency),
        "hospital_verification_distribution": _group_counts(hosp_verif),
        "donation_status_distribution": _group_counts(don_status),
        "requests_by_blood_group": _group_counts(req_blood_group),
        "requests_by_city": _group_counts(req_city),
        "requests_per_day": [{"date": d, "count": c} for d, c in day_counts.items()],
        "request_heatmap_points": heatmap_points,
        "avg_time_to_first_response_minutes": avg_first,
        "avg_time_to_fulfilment_minutes": avg_fulfil,
        "fulfilment_rate_percent": fulfil_rate,
        "includes_demo_data": includes_demo,
        "recent_activity": [
            {
                "id": ev.id,
                "request_id": ev.request_id,
                "event_type": ev.event_type,
                "description": ev.description,
                "created_at": ev.created_at,
            }
            for ev in recent_events
        ],
    }


def send_announcement(db: Session, admin_user: User, data: AnnouncementIn) -> dict:
    query = db.query(User).filter(User.status == "active", User.id != admin_user.id)
    if data.target_role != "all":
        query = query.filter(User.role == data.target_role)
    users = query.all()
    sent_count = 0
    for recipient in users:
        created = notify_user(
            db,
            recipient.id,
            "announcement",
            data.title.strip(),
            data.message.strip(),
            f"/{recipient.role}/notifications",
            actor_id=admin_user.id,
        )
        if created is not None:
            sent_count += 1
    db.commit()
    return {"sent_to": sent_count}


def list_outbox(
    db: Session,
    channel: str | None = None,
    status: str | None = None,
    limit: int = 100,
) -> list[dict]:
    query = db.query(OutboxMessage, User.name).join(User, User.id == OutboxMessage.donor_id)
    if channel:
        query = query.filter(OutboxMessage.channel == channel)
    if status:
        query = query.filter(OutboxMessage.status == status)
    rows = query.order_by(OutboxMessage.created_at.desc(), OutboxMessage.id.desc()).limit(limit).all()
    return [
        {
            "id": item.id,
            "donor_id": item.donor_id,
            "donor_name": donor_name,
            "request_id": item.request_id,
            "channel": item.channel,
            "subject": item.subject,
            "body": item.body,
            "status": item.status,
            "is_demo": item.is_demo,
            "created_at": item.created_at,
        }
        for item, donor_name in rows
    ]


def _hospital_out(profile: HospitalProfile, user: User) -> dict:
    return {
        "id": profile.id,
        "user_id": user.id,
        "hospital_name": profile.hospital_name,
        "license_no": profile.license_no,
        "address": profile.address,
        "city": profile.city,
        "contact_person": profile.contact_person,
        "verification_status": profile.verification_status,
        "email": user.email,
        "phone": user.phone,
        "account_name": user.name,
        "account_status": user.status,
        "created_at": user.created_at,
    }
