import secrets

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.donation import DonationRecord
from app.models.donor import DonorProfile
from app.models.emergency import EmergencyRequest, RequestEvent, RequestResponse
from app.models.hospital import HospitalProfile
from app.models.location import DonorLocation
from app.models.user import User, utcnow
from app.schemas.hospital import (
    DonationCreateIn,
    DonationVerifyIn,
    HospitalProfileUpdate,
    RequestCreate,
    RequestStatusUpdate,
    ResponseStatusUpdate,
)
from app.services.alert_service import dispatch_request_alerts
from app.services.audit_service import log_audit
from app.services.donation_service import (
    donor_cooldown_info,
    serialize_donation,
    verified_donation_count,
    verify_or_reject_donation,
)
from app.services.donor_service import _request_out
from app.services.feedback_service import compute_donor_reliability
from app.services.notification_service import notify_user
from app.services.settings_service import get_cooldown_days
from app.utils.geo import (
    estimate_eta_minutes,
    haversine_km,
    haversine_meters,
    resolve_hospital_coordinates,
)

UNVERIFIED_MESSAGES = {
    "pending": "Your hospital verification is pending. Donor search and emergency requests unlock after approval.",
    "rejected": "Your hospital verification was rejected. Donor search and emergency requests are unavailable.",
}


def _hospital_profile(user: User) -> HospitalProfile:
    if user.hospital_profile is None:
        raise HTTPException(status_code=404, detail="Hospital profile not found")
    return user.hospital_profile


def require_verified(user: User) -> HospitalProfile:
    profile = _hospital_profile(user)
    if profile.verification_status != "verified":
        detail = UNVERIFIED_MESSAGES.get(
            profile.verification_status,
            "Your hospital is not verified. Donor search and emergency requests are unavailable.",
        )
        raise HTTPException(status_code=403, detail=detail)
    return profile


def hospital_self(user: User) -> dict:
    profile = _hospital_profile(user)
    return {
        "id": profile.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "hospital_name": profile.hospital_name,
        "license_no": profile.license_no,
        "address": profile.address,
        "city": profile.city,
        "lat": profile.lat,
        "lng": profile.lng,
        "contact_person": profile.contact_person,
        "verification_status": profile.verification_status,
    }


def update_profile(db: Session, user: User, data: HospitalProfileUpdate) -> dict:
    profile = _hospital_profile(user)
    payload = data.model_dump(exclude_unset=True)
    if "name" in payload and payload["name"] is not None:
        user.name = payload["name"].strip()
    if "phone" in payload and payload["phone"] is not None:
        user.phone = payload["phone"].strip()
    for field in ("hospital_name", "license_no", "address", "city", "contact_person"):
        if field in payload and payload[field] is not None:
            setattr(profile, field, payload[field].strip())
    for coord in ("lat", "lng"):
        if coord in payload:
            setattr(profile, coord, payload[coord])
    resolve_hospital_coordinates(db, profile)
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return hospital_self(user)


def search_donors(
    db: Session,
    user: User,
    blood_group: str | None,
    city: str | None,
    area: str | None,
    available: bool | None,
    lat: float | None = None,
    lng: float | None = None,
    max_distance_km: float | None = None,
    hide_recent: bool = False,
) -> list[dict]:
    hospital_profile = require_verified(user)
    ref_lat = lat if lat is not None else hospital_profile.lat
    ref_lng = lng if lng is not None else hospital_profile.lng
    cooldown_days = get_cooldown_days(db)

    query = (
        db.query(DonorProfile, User)
        .join(User, User.id == DonorProfile.user_id)
        .filter(User.role == "donor", User.status == "active")
    )
    if blood_group:
        query = query.filter(DonorProfile.blood_group == blood_group)
    if city and city.strip():
        query = query.filter(func.lower(DonorProfile.city) == city.strip().lower())
    if area and area.strip():
        query = query.filter(func.lower(DonorProfile.area).like(f"%{area.strip().lower()}%"))
    if available is not None:
        query = query.filter(DonorProfile.available == available)
    rows = query.order_by(DonorProfile.available.desc(), User.name.asc()).limit(100).all()

    results = []
    for profile, donor_user in rows:
        distance = haversine_km(ref_lat, ref_lng, profile.lat, profile.lng)
        if max_distance_km is not None:
            if distance is None or distance > max_distance_km:
                continue
        cooldown = donor_cooldown_info(db, donor_user.id, cooldown_days)
        if hide_recent and cooldown["recently_donated"]:
            continue
        reliability = compute_donor_reliability(db, donor_user.id)
        results.append(
            {
                "donor_id": donor_user.id,
                "display_name": donor_user.name,
                "blood_group": profile.blood_group,
                "city": profile.city,
                "area": profile.area,
                "available": profile.available,
                "last_donation_date": profile.last_donation_date,
                "distance_km": distance,
                "verified_donations_count": verified_donation_count(db, donor_user.id),
                "days_since_last_verified_donation": cooldown["days_since_last_verified_donation"],
                "recently_donated": cooldown["recently_donated"],
                "eligibility_reminder": cooldown["eligibility_reminder"],
                "reliability_score": reliability["reliability_score"],
                "reliability_badge": reliability["reliability_badge"],
            }
        )
    if ref_lat is not None and ref_lng is not None:
        results.sort(
            key=lambda item: (
                item["recently_donated"],
                item["distance_km"] is None,
                item["distance_km"] or 0.0,
            )
        )
    else:
        results.sort(
            key=lambda item: (
                item["recently_donated"],
                not item["available"],
                item["display_name"].lower(),
            )
        )
    return results


def get_donor_public_detail(db: Session, user: User, donor_id: int) -> dict:
    hospital_profile = require_verified(user)
    row = (
        db.query(DonorProfile, User)
        .join(User, User.id == DonorProfile.user_id)
        .filter(User.id == donor_id, User.role == "donor", User.status == "active")
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Donor not found")
    profile, donor_user = row
    distance = haversine_km(hospital_profile.lat, hospital_profile.lng, profile.lat, profile.lng)
    cooldown = donor_cooldown_info(db, donor_user.id)
    reliability = compute_donor_reliability(db, donor_user.id)
    return {
        "donor_id": donor_user.id,
        "display_name": donor_user.name,
        "blood_group": profile.blood_group,
        "city": profile.city,
        "area": profile.area,
        "available": profile.available,
        "last_donation_date": profile.last_donation_date,
        "distance_km": distance,
        "verified_donations_count": verified_donation_count(db, donor_user.id),
        "days_since_last_verified_donation": cooldown["days_since_last_verified_donation"],
        "recently_donated": cooldown["recently_donated"],
        "eligibility_reminder": cooldown["eligibility_reminder"],
        "reliability_score": reliability["reliability_score"],
        "reliability_badge": reliability["reliability_badge"],
    }


def create_request(db: Session, user: User, data: RequestCreate) -> dict:
    profile = require_verified(user)
    hosp_lat, hosp_lng = resolve_hospital_coordinates(db, profile)
    request = EmergencyRequest(
        hospital_id=user.id,
        title=data.title.strip(),
        blood_group=data.blood_group,
        units=data.units,
        urgency=data.urgency,
        city=data.city.strip(),
        area=data.area.strip() if data.area else None,
        lat=hosp_lat,
        lng=hosp_lng,
        contact_info=data.contact_info.strip() if data.contact_info else None,
        description=data.description.strip(),
        status="open",
    )
    db.add(request)
    db.flush()
    db.add(
        RequestEvent(
            request_id=request.id,
            actor_id=user.id,
            event_type="created",
            status_value="open",
            description=f"Request created by {profile.hospital_name} ({data.urgency} urgency).",
        )
    )

    matching_donors = (
        db.query(User)
        .options(joinedload(User.donor_profile))
        .join(DonorProfile, DonorProfile.user_id == User.id)
        .filter(
            User.role == "donor",
            User.status == "active",
            DonorProfile.blood_group == data.blood_group,
            func.lower(DonorProfile.city) == data.city.strip().lower(),
            DonorProfile.available.is_(True),
        )
        .all()
    )
    for donor in matching_donors:
        if donor.donor_profile is None or donor.donor_profile.alert_in_app:
            notify_user(
                db,
                donor.id,
                "emergency_request",
                f"{data.urgency.capitalize()} {data.blood_group} request in {data.city.strip()}",
                f"{profile.hospital_name} in {data.city.strip()} posted a {data.urgency} {data.blood_group} blood request: '{data.title.strip()}'.",
                f"/donor/requests/{request.id}",
                request_id=request.id,
                urgency=data.urgency,
                actor_id=user.id,
                event_key=f"req_created:{request.id}",
                message_key="notif.emergency_request",
                message_params={
                    "urgency": data.urgency,
                    "blood_group": data.blood_group,
                    "hospital": profile.hospital_name,
                    "city": data.city.strip(),
                    "title": data.title.strip(),
                },
            )
        dispatch_request_alerts(db, donor, request, profile.hospital_name)

    db.commit()
    db.refresh(request)
    return _request_out(request, profile.hospital_name)


def list_requests(db: Session, user: User) -> list[dict]:
    profile = _hospital_profile(user)
    rows = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses))
        .filter(EmergencyRequest.hospital_id == user.id)
        .order_by(EmergencyRequest.created_at.desc())
        .all()
    )
    seen = set()
    result = []
    for request in rows:
        if request.id in seen:
            continue
        seen.add(request.id)
        result.append(_request_out(request, profile.hospital_name))
    return result


def _own_request(db: Session, user: User, request_id: int) -> EmergencyRequest:
    request = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses), joinedload(EmergencyRequest.events))
        .filter(EmergencyRequest.id == request_id, EmergencyRequest.hospital_id == user.id)
        .first()
    )
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return request


def _serialize_responses(db: Session, request_id: int) -> list[dict]:
    cooldown_days = get_cooldown_days(db)
    rows = (
        db.query(RequestResponse, User, DonorProfile)
        .join(User, User.id == RequestResponse.donor_id)
        .join(DonorProfile, DonorProfile.user_id == User.id)
        .filter(RequestResponse.request_id == request_id)
        .order_by(RequestResponse.created_at.desc())
        .all()
    )
    items = []
    for response, donor_user, profile in rows:
        cooldown = donor_cooldown_info(db, donor_user.id, cooldown_days)
        reliability = compute_donor_reliability(db, donor_user.id)
        items.append(
            {
                "id": response.id,
                "donor_id": donor_user.id,
                "status": response.status,
                "created_at": response.created_at,
                "updated_at": response.updated_at,
                "display_name": donor_user.name,
                "blood_group": profile.blood_group,
                "area": profile.area,
                "available": profile.available,
                "days_since_last_verified_donation": cooldown["days_since_last_verified_donation"],
                "recently_donated": cooldown["recently_donated"],
                "eligibility_reminder": cooldown["eligibility_reminder"],
                "reliability_score": reliability["reliability_score"],
                "reliability_badge": reliability["reliability_badge"],
            }
        )
    items.sort(key=lambda item: (item["recently_donated"],))
    return items


def list_responses(db: Session, user: User, request_id: int) -> list[dict]:
    _hospital_profile(user)
    request = _own_request(db, user, request_id)
    return _serialize_responses(db, request.id)


def get_request_detail(db: Session, user: User, request_id: int) -> dict:
    profile = _hospital_profile(user)
    request = _own_request(db, user, request_id)
    payload = _request_out(request, profile.hospital_name)
    payload["responses"] = _serialize_responses(db, request.id)
    payload["events"] = [
        {
            "id": ev.id,
            "event_type": ev.event_type,
            "status_value": ev.status_value,
            "description": ev.description,
            "created_at": ev.created_at,
        }
        for ev in request.events
    ]
    return payload


def update_request_status(db: Session, user: User, request_id: int, data: RequestStatusUpdate) -> dict:
    profile = require_verified(user)
    request = _own_request(db, user, request_id)
    old_status = request.status
    request.status = data.status
    request.updated_at = utcnow()
    note_text = f" ({data.note.strip()})" if data.note and data.note.strip() else ""
    if old_status != data.status:
        db.add(
            RequestEvent(
                request_id=request.id,
                actor_id=user.id,
                event_type="status_changed",
                status_value=data.status,
                description=f"Status updated from {old_status} to {data.status}{note_text}.",
            )
        )
        if data.status in ("in_progress", "fulfilled", "cancelled"):
            for response in request.responses:
                notify_user(
                    db,
                    response.donor_id,
                    "request_status",
                    f"Request status: {data.status.replace('_', ' ')}",
                    f"{profile.hospital_name} updated '{request.title}' to {data.status.replace('_', ' ')}.",
                    f"/donor/requests/{request.id}",
                    request_id=request.id,
                    urgency=request.urgency,
                    actor_id=user.id,
                    event_key=f"req_status:{request.id}:{data.status}",
                    message_key="notif.request_status",
                    message_params={
                        "hospital": profile.hospital_name,
                        "title": request.title,
                        "status": data.status,
                    },
                )
    if data.status in ("fulfilled", "cancelled"):
        db.query(DonorLocation).filter(DonorLocation.request_id == request.id).delete(synchronize_session=False)
    db.commit()
    return get_request_detail(db, user, request.id)


def _stop_donor_location(db: Session, request_id: int, donor_id: int) -> None:
    loc = (
        db.query(DonorLocation)
        .filter(DonorLocation.request_id == request_id, DonorLocation.donor_id == donor_id)
        .first()
    )
    if loc is not None:
        loc.sharing_active = False
        loc.latitude = None
        loc.longitude = None
        loc.accuracy = None
        loc.updated_at = utcnow()


def update_response_status(
    db: Session,
    user: User,
    request_id: int,
    response_id: int,
    data: ResponseStatusUpdate,
) -> dict:
    profile = require_verified(user)
    request = _own_request(db, user, request_id)
    response = (
        db.query(RequestResponse)
        .filter(RequestResponse.id == response_id, RequestResponse.request_id == request.id)
        .first()
    )
    if response is None:
        raise HTTPException(status_code=404, detail="Donor response not found")
    previous_status = response.status
    response.status = data.status
    response.updated_at = utcnow()
    if data.status in ("contacted", "donation_confirmed") and request.status in ("open", "responses_received"):
        request.status = "in_progress"
        request.updated_at = utcnow()
    if data.status == "donation_confirmed":
        _stop_donor_location(db, request.id, response.donor_id)
    donor = db.get(User, response.donor_id)
    donor_name = donor.name if donor else "Donor"
    if previous_status != data.status:
        db.add(
            RequestEvent(
                request_id=request.id,
                actor_id=user.id,
                event_type="coordination",
                status_value=data.status,
                description=f"{profile.hospital_name} marked {donor_name} as {data.status.replace('_', ' ')}.",
            )
        )
        notify_user(
            db,
            response.donor_id,
            "request_status",
            f"Response marked {data.status.replace('_', ' ')}",
            f"{profile.hospital_name} marked your response on '{request.title}' as {data.status.replace('_', ' ')}.",
            f"/donor/requests/{request.id}",
            request_id=request.id,
            urgency=request.urgency,
            actor_id=user.id,
            event_key=f"resp_status:{response.id}:{data.status}",
        )
    db.commit()
    return get_request_detail(db, user, request.id)


def get_donor_locations(db: Session, user: User, request_id: int) -> dict:
    profile = _hospital_profile(user)
    request = db.get(EmergencyRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.hospital_id != user.id:
        raise HTTPException(status_code=403, detail="You do not have access to this request's donor locations")

    hosp_lat, hosp_lng = resolve_hospital_coordinates(db, profile, request)
    db.commit()

    if request.status in ("fulfilled", "cancelled"):
        return {
            "request_id": request.id,
            "request_status": request.status,
            "hospital": {
                "hospital_name": profile.hospital_name,
                "latitude": hosp_lat,
                "longitude": hosp_lng,
            },
            "donors": [],
            "donor_statuses": [],
        }

    accepted_rows = (
        db.query(RequestResponse, User, DonorProfile)
        .join(User, User.id == RequestResponse.donor_id)
        .join(DonorProfile, DonorProfile.user_id == User.id)
        .filter(
            RequestResponse.request_id == request.id,
            RequestResponse.status.in_(["accepted", "contacted"]),
        )
        .order_by(RequestResponse.updated_at.desc())
        .all()
    )
    loc_rows = db.query(DonorLocation).filter(DonorLocation.request_id == request.id).all()
    loc_by_donor = {loc.donor_id: loc for loc in loc_rows}

    donors_out = []
    donor_statuses = []
    for resp, donor_user, donor_profile in accepted_rows:
        loc = loc_by_donor.get(donor_user.id)
        if loc is not None and loc.sharing_active:
            sharing_status = "sharing"
        elif loc is not None and not loc.sharing_active:
            sharing_status = "stopped_sharing"
        else:
            sharing_status = "not_sharing"

        donor_statuses.append(
            {
                "donor_id": donor_user.id,
                "display_name": donor_user.name,
                "blood_group": donor_profile.blood_group,
                "response_status": resp.status,
                "sharing_status": sharing_status,
                "updated_at": loc.updated_at if loc is not None else None,
            }
        )

        if loc is not None and loc.sharing_active and loc.latitude is not None and loc.longitude is not None:
            distance_m = haversine_meters(hosp_lat, hosp_lng, loc.latitude, loc.longitude)
            distance = round(distance_m / 1000.0, 1) if distance_m is not None else None
            eta_minutes = estimate_eta_minutes(distance)
            donors_out.append(
                {
                    "donor_id": donor_user.id,
                    "display_name": donor_user.name,
                    "blood_group": donor_profile.blood_group,
                    "latitude": loc.latitude,
                    "longitude": loc.longitude,
                    "accuracy": loc.accuracy,
                    "updated_at": loc.updated_at,
                    "distance_km": distance,
                    "eta_minutes": eta_minutes,
                    "arrived_nearby": distance_m is not None and distance_m < 100.0,
                }
            )

    donors_out.sort(key=lambda item: item["updated_at"], reverse=True)
    return {
        "request_id": request.id,
        "request_status": request.status,
        "hospital": {
            "hospital_name": profile.hospital_name,
            "latitude": hosp_lat,
            "longitude": hosp_lng,
        },
        "donors": donors_out,
        "donor_statuses": donor_statuses,
    }


def create_donation(db: Session, user: User, data: DonationCreateIn, client_ip: str | None = None) -> dict:
    profile = require_verified(user)
    donor = db.query(User).filter(User.id == data.donor_id, User.role == "donor").first()
    if donor is None or donor.donor_profile is None:
        raise HTTPException(status_code=404, detail="Donor not found")

    req = None
    if data.request_id is not None:
        req = _own_request(db, user, data.request_id)

    ref_code = f"DON-{data.donation_date.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    donation = DonationRecord(
        donor_id=donor.id,
        hospital_id=user.id,
        request_id=req.id if req else None,
        blood_group=donor.donor_profile.blood_group,
        units=data.units,
        donation_date=data.donation_date,
        verification_status="pending",
        reference_code=ref_code,
        notes=data.notes.strip() if data.notes else None,
        is_demo=False,
    )
    db.add(donation)
    db.flush()

    if req is not None:
        resp = (
            db.query(RequestResponse)
            .filter(RequestResponse.request_id == req.id, RequestResponse.donor_id == donor.id)
            .first()
        )
        if resp is not None:
            resp.status = "donation_confirmed"
            resp.updated_at = utcnow()
        _stop_donor_location(db, req.id, donor.id)
        db.add(
            RequestEvent(
                request_id=req.id,
                actor_id=user.id,
                event_type="donation_recorded",
                status_value=req.status,
                description=f"Donation record {ref_code} logged for {donor.name}.",
            )
        )

    if data.verify_now:
        log_audit(
            db,
            actor_id=user.id,
            action="donation_verification",
            target_type="donation",
            target_id=donation.id,
            ip=client_ip,
            detail=f"{ref_code}: pending -> verified",
        )
        donation = verify_or_reject_donation(db, donation, user, "verified", data.notes)
    else:
        notify_user(
            db,
            donor.id,
            "donation_pending",
            "Donation recorded (pending verification)",
            f"{profile.hospital_name} recorded a donation ({ref_code}) pending verification.",
            "/donor/donations",
        )
        db.commit()
        db.refresh(donation)

    return serialize_donation(db, donation)


def list_donations(db: Session, user: User) -> list[dict]:
    _hospital_profile(user)
    rows = (
        db.query(DonationRecord)
        .options(joinedload(DonationRecord.certificate))
        .filter(DonationRecord.hospital_id == user.id)
        .order_by(DonationRecord.created_at.desc(), DonationRecord.id.desc())
        .all()
    )
    return [serialize_donation(db, row) for row in rows]


def verify_donation(
    db: Session,
    user: User,
    donation_id: int,
    data: DonationVerifyIn,
    client_ip: str | None = None,
) -> dict:
    require_verified(user)
    donation = (
        db.query(DonationRecord)
        .options(joinedload(DonationRecord.certificate))
        .filter(DonationRecord.id == donation_id, DonationRecord.hospital_id == user.id)
        .first()
    )
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation record not found")
    old_status = donation.verification_status
    log_audit(
        db,
        actor_id=user.id,
        action="donation_verification",
        target_type="donation",
        target_id=donation.id,
        ip=client_ip,
        detail=f"{donation.reference_code}: {old_status} -> {data.status}",
    )
    updated = verify_or_reject_donation(db, donation, user, data.status, data.notes)
    return serialize_donation(db, updated)
