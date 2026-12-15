from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.rate_limit import check_rate_limit
from app.models.achievement import DonorAchievement
from app.models.donation import Certificate, DonationRecord
from app.models.donor import DonorProfile
from app.models.emergency import EmergencyRequest, RequestEvent, RequestResponse
from app.models.hospital import HospitalProfile
from app.models.location import DonorLocation
from app.models.user import User, utcnow
from app.schemas.donor import AlertPreferencesUpdate, AvailabilityUpdate, DonorProfileUpdate
from app.schemas.hospital import RespondIn
from app.schemas.location import LocationShareIn
from app.services.donation_service import (
    donor_cooldown_info,
    ensure_achievements,
    serialize_certificate,
    serialize_donation,
    verified_donation_count,
)
from app.services.feedback_service import compute_donor_reliability, donor_reliability_summary
from app.services.notification_service import notify_user
from app.services.serializers import completion_percent
from app.utils.geo import (
    estimate_eta_minutes,
    haversine_km,
    haversine_meters,
    resolve_hospital_coordinates,
)
from app.utils.qr_pdf import generate_certificate_pdf


def _donor_profile(user: User) -> DonorProfile:
    if user.donor_profile is None:
        raise HTTPException(status_code=404, detail="Donor profile not found")
    return user.donor_profile


def donor_self(db: Session, user: User) -> dict:
    profile = _donor_profile(user)
    cooldown = donor_cooldown_info(db, user.id)
    reliability = compute_donor_reliability(db, user.id)
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "blood_group": profile.blood_group,
        "city": profile.city,
        "area": profile.area,
        "address": profile.address,
        "lat": profile.lat,
        "lng": profile.lng,
        "available": profile.available,
        "last_donation_date": profile.last_donation_date,
        "completion_percent": completion_percent(user),
        "verified_donations_count": verified_donation_count(db, user.id),
        "last_verified_donation_date": cooldown["last_verified_donation_date"],
        "days_since_last_verified_donation": cooldown["days_since_last_verified_donation"],
        "recently_donated": cooldown["recently_donated"],
        "eligibility_reminder": cooldown["eligibility_reminder"],
        "next_suggested_date": cooldown["next_suggested_date"],
        "cooldown_days": cooldown["cooldown_days"],
        "reliability_score": reliability["reliability_score"],
        "reliability_badge": reliability["reliability_badge"],
    }


def update_profile(db: Session, user: User, data: DonorProfileUpdate) -> dict:
    profile = _donor_profile(user)
    payload = data.model_dump(exclude_unset=True)
    if "name" in payload and payload["name"] is not None:
        user.name = payload["name"].strip()
    if "phone" in payload and payload["phone"] is not None:
        user.phone = payload["phone"].strip()
    for field in ("blood_group", "lat", "lng", "available", "last_donation_date"):
        if field in payload:
            setattr(profile, field, payload[field])
    for str_field in ("city", "area"):
        if str_field in payload and payload[str_field] is not None:
            setattr(profile, str_field, payload[str_field].strip())
    if "address" in payload:
        profile.address = payload["address"].strip() if payload["address"] else None
    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return donor_self(db, user)


def set_availability(db: Session, user: User, data: AvailabilityUpdate) -> dict:
    profile = _donor_profile(user)
    profile.available = data.available
    db.commit()
    db.refresh(user)
    return donor_self(db, user)


def _request_out(
    request: EmergencyRequest,
    hospital_name: str,
    donor_id: int | None = None,
    cooldown: dict | None = None,
    *,
    hospital_address: str | None = None,
    hospital_city: str | None = None,
    hospital_lat: float | None = None,
    hospital_lng: float | None = None,
    distance_km: float | None = None,
    sharing_active: bool = False,
    donor_last_lat: float | None = None,
    donor_last_lng: float | None = None,
) -> dict:
    mine = None
    if donor_id is not None:
        for response in request.responses:
            if response.donor_id == donor_id:
                mine = response.status
                break
    accepted_count = sum(
        1 for response in request.responses if response.status in ("accepted", "contacted", "donation_confirmed")
    )
    return {
        "id": request.id,
        "title": request.title,
        "blood_group": request.blood_group,
        "units": request.units,
        "urgency": request.urgency,
        "city": request.city,
        "area": request.area,
        "contact_info": request.contact_info,
        "description": request.description,
        "status": request.status,
        "escalation_level": request.escalation_level or 0,
        "last_escalated_at": request.last_escalated_at,
        "created_at": request.created_at,
        "updated_at": request.updated_at,
        "hospital_name": hospital_name,
        "hospital_address": hospital_address,
        "hospital_city": hospital_city,
        "hospital_lat": hospital_lat,
        "hospital_lng": hospital_lng,
        "distance_km": distance_km,
        "sharing_active": sharing_active,
        "donor_last_lat": donor_last_lat,
        "donor_last_lng": donor_last_lng,
        "response_count": len(request.responses),
        "accepted_count": accepted_count,
        "my_response": mine,
        "donor_days_since_last_verified_donation": cooldown["days_since_last_verified_donation"] if cooldown else None,
        "donor_recently_donated": cooldown["recently_donated"] if cooldown else False,
        "donor_eligibility_reminder": cooldown["eligibility_reminder"] if cooldown else None,
    }


def _donor_request_geo_context(
    db: Session,
    user: User,
    profile: DonorProfile,
    request: EmergencyRequest,
    hospital: HospitalProfile | None,
) -> dict:
    hosp_lat, hosp_lng = resolve_hospital_coordinates(db, hospital, request)
    loc = (
        db.query(DonorLocation)
        .filter(DonorLocation.request_id == request.id, DonorLocation.donor_id == user.id)
        .first()
    )
    mine = next((r.status for r in request.responses if r.donor_id == user.id), None)
    is_active = request.status not in ("fulfilled", "cancelled")
    sharing_active = bool(
        is_active and mine in ("accepted", "contacted") and loc is not None and loc.sharing_active
    )
    donor_lat = loc.latitude if (sharing_active and loc is not None and loc.latitude is not None) else profile.lat
    donor_lng = loc.longitude if (sharing_active and loc is not None and loc.longitude is not None) else profile.lng
    distance_km = haversine_km(donor_lat, donor_lng, hosp_lat, hosp_lng)
    return {
        "hospital_address": hospital.address if hospital else None,
        "hospital_city": hospital.city if hospital else request.city,
        "hospital_lat": hosp_lat,
        "hospital_lng": hosp_lng,
        "distance_km": distance_km,
        "sharing_active": sharing_active,
        "donor_last_lat": donor_lat,
        "donor_last_lng": donor_lng,
    }


def matching_requests(db: Session, user: User) -> list[dict]:
    profile = _donor_profile(user)
    cooldown = donor_cooldown_info(db, user.id)
    rows = (
        db.query(EmergencyRequest, HospitalProfile)
        .join(HospitalProfile, HospitalProfile.user_id == EmergencyRequest.hospital_id)
        .options(joinedload(EmergencyRequest.responses))
        .filter(
            EmergencyRequest.blood_group == profile.blood_group,
            func.lower(EmergencyRequest.city) == profile.city.strip().lower(),
            EmergencyRequest.status.in_(["open", "responses_received", "in_progress"]),
        )
        .order_by(EmergencyRequest.created_at.desc())
        .all()
    )
    unique = []
    seen = set()
    for request, hospital in rows:
        if request.id in seen:
            continue
        seen.add(request.id)
        geo_ctx = _donor_request_geo_context(db, user, profile, request, hospital)
        unique.append(_request_out(request, hospital.hospital_name, user.id, cooldown, **geo_ctx))
    db.commit()
    return unique


def get_request_detail(db: Session, user: User, request_id: int) -> dict:
    profile = _donor_profile(user)
    cooldown = donor_cooldown_info(db, user.id)
    request = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses), joinedload(EmergencyRequest.events))
        .filter(EmergencyRequest.id == request_id)
        .first()
    )
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    already_responded = any(r.donor_id == user.id for r in request.responses)
    matches = (
        request.blood_group == profile.blood_group
        and request.city.strip().lower() == profile.city.strip().lower()
    )
    if not already_responded and not matches:
        raise HTTPException(status_code=403, detail="This request does not match your profile")
    hospital = db.query(HospitalProfile).filter(HospitalProfile.user_id == request.hospital_id).first()
    hospital_name = hospital.hospital_name if hospital else "Hospital"
    geo_ctx = _donor_request_geo_context(db, user, profile, request, hospital)
    db.commit()
    payload = _request_out(request, hospital_name, user.id, cooldown, **geo_ctx)
    payload["responses"] = []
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


def respond_to_request(db: Session, user: User, request_id: int, data: RespondIn) -> dict:
    profile = _donor_profile(user)
    request = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses))
        .filter(EmergencyRequest.id == request_id)
        .first()
    )
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.status in ("fulfilled", "cancelled"):
        raise HTTPException(status_code=400, detail="This request is no longer accepting responses")
    if request.blood_group != profile.blood_group or request.city.strip().lower() != profile.city.strip().lower():
        raise HTTPException(status_code=403, detail="This request does not match your blood group and city")

    existing = (
        db.query(RequestResponse)
        .filter(RequestResponse.request_id == request.id, RequestResponse.donor_id == user.id)
        .first()
    )
    previous_status = existing.status if existing is not None else None
    if existing is None:
        existing = RequestResponse(request_id=request.id, donor_id=user.id, status=data.status)
        db.add(existing)
    else:
        existing.status = data.status
        existing.updated_at = utcnow()
    if request.status == "open":
        request.status = "responses_received"
    request.updated_at = utcnow()

    if previous_status != data.status:
        db.add(
            RequestEvent(
                request_id=request.id,
                actor_id=user.id,
                event_type="donor_response",
                status_value=data.status,
                description=f"{user.name} responded: {data.status}.",
            )
        )
        notify_user(
            db,
            request.hospital_id,
            "request_response",
            f"Donor {data.status} request",
            f"{user.name} {data.status} your emergency request '{request.title}'.",
            f"/hospital/requests/{request.id}",
            request_id=request.id,
            urgency=request.urgency,
            actor_id=user.id,
            event_key=f"resp:{request.id}:{user.id}:{data.status}",
            message_key="notif.request_response",
            message_params={
                "donor": user.name,
                "decision": data.status,
                "title": request.title,
            },
        )

    loc = (
        db.query(DonorLocation)
        .filter(DonorLocation.request_id == request.id, DonorLocation.donor_id == user.id)
        .first()
    )
    if data.status == "accepted":
        if data.share_location:
            was_sharing = loc is not None and loc.sharing_active
            if loc is None:
                loc = DonorLocation(
                    request_id=request.id,
                    donor_id=user.id,
                    sharing_active=True,
                    updated_at=utcnow(),
                )
                db.add(loc)
            else:
                loc.sharing_active = True
                loc.updated_at = utcnow()
            if not was_sharing:
                notify_user(
                    db,
                    request.hospital_id,
                    "location_sharing",
                    f"Donor {user.name} is on the way",
                    f"Donor {user.name} started sharing live location for '{request.title}'.",
                    f"/hospital/requests/{request.id}",
                    request_id=request.id,
                    urgency=request.urgency,
                    actor_id=user.id,
                    message_key="notif.location_sharing",
                    message_params={"donor": user.name, "title": request.title},
                )
        elif loc is not None and loc.sharing_active:
            loc.sharing_active = False
            loc.latitude = None
            loc.longitude = None
            loc.accuracy = None
            loc.updated_at = utcnow()
    elif data.status == "declined" and loc is not None:
        was_sharing = loc.sharing_active
        loc.sharing_active = False
        loc.latitude = None
        loc.longitude = None
        loc.accuracy = None
        loc.updated_at = utcnow()
        if was_sharing:
            notify_user(
                db,
                request.hospital_id,
                "location_stopped",
                f"Donor {user.name} stopped sharing location",
                f"{user.name} declined and stopped sharing live location for '{request.title}'.",
                f"/hospital/requests/{request.id}",
                request_id=request.id,
                urgency=request.urgency,
                actor_id=user.id,
                message_key="notif.location_stopped",
                message_params={"donor": user.name, "title": request.title},
            )

    db.commit()
    hospital = db.query(HospitalProfile).filter(HospitalProfile.user_id == request.hospital_id).first()
    hospital_name = hospital.hospital_name if hospital else "Hospital"
    request = (
        db.query(EmergencyRequest)
        .options(joinedload(EmergencyRequest.responses))
        .filter(EmergencyRequest.id == request.id)
        .first()
    )
    geo_ctx = _donor_request_geo_context(db, user, profile, request, hospital)
    return _request_out(request, hospital_name, user.id, **geo_ctx)


def response_history(db: Session, user: User) -> list[dict]:
    _donor_profile(user)
    rows = (
        db.query(RequestResponse, EmergencyRequest, HospitalProfile.hospital_name)
        .join(EmergencyRequest, EmergencyRequest.id == RequestResponse.request_id)
        .join(HospitalProfile, HospitalProfile.user_id == EmergencyRequest.hospital_id)
        .filter(RequestResponse.donor_id == user.id)
        .order_by(RequestResponse.updated_at.desc(), RequestResponse.created_at.desc())
        .all()
    )
    return [
        {
            "id": resp.id,
            "request_id": req.id,
            "request_title": req.title,
            "hospital_name": hospital_name,
            "blood_group": req.blood_group,
            "units": req.units,
            "urgency": req.urgency,
            "city": req.city,
            "request_status": req.status,
            "response_status": resp.status,
            "responded_at": resp.created_at,
            "updated_at": resp.updated_at,
        }
        for resp, req, hospital_name in rows
    ]


def donor_donations(db: Session, user: User) -> list[dict]:
    _donor_profile(user)
    rows = (
        db.query(DonationRecord)
        .options(joinedload(DonationRecord.certificate))
        .filter(DonationRecord.donor_id == user.id)
        .order_by(DonationRecord.donation_date.desc(), DonationRecord.id.desc())
        .all()
    )
    return [serialize_donation(db, row) for row in rows]


def donor_certificates(db: Session, user: User) -> list[dict]:
    _donor_profile(user)
    certs = (
        db.query(Certificate)
        .join(DonationRecord, DonationRecord.id == Certificate.donation_id)
        .options(joinedload(Certificate.donation))
        .filter(
            Certificate.donor_id == user.id,
            DonationRecord.verification_status == "verified",
        )
        .order_by(Certificate.issued_at.desc())
        .all()
    )
    return [serialize_certificate(db, cert) for cert in certs]


def download_certificate_pdf(db: Session, user: User, cert_id: int, frontend_origin: str) -> tuple[bytes, str]:
    _donor_profile(user)
    cert = (
        db.query(Certificate)
        .options(joinedload(Certificate.donation))
        .filter(Certificate.id == cert_id, Certificate.donor_id == user.id)
        .first()
    )
    if cert is None or cert.donation is None or cert.donation.verification_status != "verified":
        raise HTTPException(status_code=404, detail="Verified certificate not found")
    hospital = db.query(HospitalProfile).filter(HospitalProfile.user_id == cert.hospital_id).first()
    verify_url = f"{frontend_origin.rstrip('/')}/verify/{cert.verification_token}"
    pdf_bytes = generate_certificate_pdf(
        donor_name=user.name,
        blood_group=cert.donation.blood_group,
        donation_date=cert.donation.donation_date,
        hospital_name=hospital.hospital_name if hospital else "Hospital",
        hospital_city=hospital.city if hospital else "",
        certificate_number=cert.certificate_number,
        issued_at=cert.issued_at,
        verify_url=verify_url,
    )
    return pdf_bytes, f"{cert.certificate_number}.pdf"


def donor_achievements(db: Session, user: User) -> dict:
    _donor_profile(user)
    all_items = ensure_achievements(db)
    count = verified_donation_count(db, user.id)
    earned_rows = (
        db.query(DonorAchievement)
        .filter(DonorAchievement.donor_id == user.id)
        .all()
    )
    earned_map = {row.achievement_id: row.unlocked_at for row in earned_rows}

    items_out = []
    next_milestone = None
    for item in all_items:
        unlocked = item.id in earned_map
        if not unlocked and next_milestone is None:
            next_milestone = item.milestone_donations
        items_out.append(
            {
                "id": item.id,
                "code": item.code,
                "title": item.title,
                "description": item.description,
                "milestone_donations": item.milestone_donations,
                "badge_color": item.badge_color,
                "unlocked": unlocked,
                "unlocked_at": earned_map.get(item.id),
            }
        )
    return {
        "verified_donations_count": count,
        "unlocked_count": len(earned_map),
        "total_count": len(all_items),
        "next_milestone": next_milestone,
        "achievements": items_out,
    }


def share_request_location(db: Session, user: User, request_id: int, data: LocationShareIn) -> dict:
    _donor_profile(user)
    check_rate_limit("location_update", f"donor:{user.id}", limit=60, window_seconds=60)
    request = db.get(EmergencyRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Request not found")
    resp = (
        db.query(RequestResponse)
        .filter(RequestResponse.request_id == request_id, RequestResponse.donor_id == user.id)
        .first()
    )
    if resp is None or resp.status not in ("accepted", "contacted"):
        raise HTTPException(
            status_code=403,
            detail="Only donors who accepted this request can share live location",
        )
    if request.status in ("fulfilled", "cancelled"):
        raise HTTPException(status_code=400, detail="Location sharing is closed for completed or cancelled requests")

    loc = (
        db.query(DonorLocation)
        .filter(DonorLocation.request_id == request_id, DonorLocation.donor_id == user.id)
        .first()
    )
    was_sharing = loc is not None and loc.sharing_active
    now = utcnow()
    if loc is None:
        loc = DonorLocation(
            request_id=request_id,
            donor_id=user.id,
            latitude=data.latitude,
            longitude=data.longitude,
            accuracy=data.accuracy,
            sharing_active=True,
            updated_at=now,
        )
        db.add(loc)
    else:
        loc.latitude = data.latitude
        loc.longitude = data.longitude
        loc.accuracy = data.accuracy
        loc.sharing_active = True
        loc.updated_at = now

    hospital = db.query(HospitalProfile).filter(HospitalProfile.user_id == request.hospital_id).first()
    hosp_lat, hosp_lng = resolve_hospital_coordinates(db, hospital, request)
    distance_m = haversine_meters(hosp_lat, hosp_lng, data.latitude, data.longitude)
    distance_km = round(distance_m / 1000.0, 1) if distance_m is not None else None
    eta_minutes = estimate_eta_minutes(distance_km)
    arrived_nearby = distance_m is not None and distance_m < 100.0

    if not was_sharing:
        notify_user(
            db,
            request.hospital_id,
            "location_sharing",
            f"Donor {user.name} is on the way",
            f"Donor {user.name} started sharing live location for '{request.title}'.",
            f"/hospital/requests/{request.id}",
            request_id=request.id,
            urgency=request.urgency,
            actor_id=user.id,
            message_key="notif.location_sharing",
            message_params={"donor": user.name, "title": request.title},
        )
    if arrived_nearby:
        hospital_name = hospital.hospital_name if hospital else "the hospital"
        notify_user(
            db,
            request.hospital_id,
            "donor_arrived",
            f"Donor {user.name} arrived nearby",
            f"Donor {user.name} is within 100 m of {hospital_name} for '{request.title}'.",
            f"/hospital/requests/{request.id}",
            request_id=request.id,
            urgency=request.urgency,
            actor_id=user.id,
            event_key=f"loc_arrived:{request.id}:{user.id}",
            message_key="notif.donor_arrived",
            message_params={"donor": user.name, "hospital": hospital_name, "title": request.title},
        )

    db.commit()
    db.refresh(loc)
    return {
        "request_id": loc.request_id,
        "sharing_active": loc.sharing_active,
        "latitude": loc.latitude,
        "longitude": loc.longitude,
        "accuracy": loc.accuracy,
        "updated_at": loc.updated_at,
        "distance_km": distance_km,
        "eta_minutes": eta_minutes,
        "arrived_nearby": arrived_nearby,
    }


def stop_request_location(db: Session, user: User, request_id: int) -> dict:
    _donor_profile(user)
    loc = (
        db.query(DonorLocation)
        .filter(DonorLocation.request_id == request_id, DonorLocation.donor_id == user.id)
        .first()
    )
    was_sharing = loc is not None and loc.sharing_active
    now = utcnow()
    if loc is not None:
        loc.sharing_active = False
        loc.latitude = None
        loc.longitude = None
        loc.accuracy = None
        loc.updated_at = now
        if was_sharing:
            request = db.get(EmergencyRequest, request_id)
            if request is not None:
                notify_user(
                    db,
                    request.hospital_id,
                    "location_stopped",
                    f"Donor {user.name} stopped sharing location",
                    f"Donor {user.name} stopped sharing live location for '{request.title}'.",
                    f"/hospital/requests/{request.id}",
                    request_id=request.id,
                    urgency=request.urgency,
                    actor_id=user.id,
                    message_key="notif.location_stopped",
                    message_params={"donor": user.name, "title": request.title},
                )
        db.commit()
    return {
        "request_id": request_id,
        "sharing_active": False,
        "latitude": None,
        "longitude": None,
        "accuracy": None,
        "updated_at": now if loc is not None else None,
        "distance_km": None,
        "eta_minutes": None,
        "arrived_nearby": False,
    }


def get_alert_preferences(user: User) -> dict:
    profile = _donor_profile(user)
    return {
        "alert_in_app": profile.alert_in_app,
        "alert_email": profile.alert_email,
        "alert_sms": profile.alert_sms,
        "alert_whatsapp": profile.alert_whatsapp,
    }


def update_alert_preferences(db: Session, user: User, data: AlertPreferencesUpdate) -> dict:
    profile = _donor_profile(user)
    payload = data.model_dump(exclude_unset=True)
    for field in ("alert_in_app", "alert_email", "alert_sms", "alert_whatsapp"):
        if field in payload and payload[field] is not None:
            setattr(profile, field, payload[field])
    db.commit()
    db.refresh(profile)
    return get_alert_preferences(user)


def get_donor_feedback_summary(db: Session, user: User) -> dict:
    _donor_profile(user)
    return donor_reliability_summary(db, user.id)
