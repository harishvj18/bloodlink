from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.donation import Certificate, DonationRecord
from app.models.emergency import EmergencyRequest
from app.models.hospital import HospitalProfile
from app.models.inventory import BloodInventory
from app.models.user import User
from app.services.inventory_service import stock_status


def public_stats(db: Session) -> dict:
    donors = db.query(User).filter(User.role == "donor", User.status == "active").count()
    verified_hospitals = (
        db.query(HospitalProfile)
        .filter(HospitalProfile.verification_status == "verified")
        .count()
    )
    active_requests = (
        db.query(EmergencyRequest)
        .filter(EmergencyRequest.status.in_(["open", "responses_received", "in_progress"]))
        .count()
    )
    verified_donations = (
        db.query(DonationRecord)
        .filter(DonationRecord.verification_status == "verified")
        .count()
    )
    includes_demo = (
        db.query(User).filter(User.email.like("%@bloodlink.demo")).first() is not None
        or db.query(DonationRecord).filter(DonationRecord.is_demo.is_(True)).first() is not None
    )
    return {
        "donors": donors,
        "verified_hospitals": verified_hospitals,
        "active_requests": active_requests,
        "verified_donations": verified_donations,
        "includes_demo_data": includes_demo,
    }


def verify_certificate_public(db: Session, code: str) -> dict:
    cleaned = code.strip()
    cert = (
        db.query(Certificate)
        .options(joinedload(Certificate.donation))
        .filter(
            (Certificate.verification_token == cleaned)
            | (Certificate.certificate_number == cleaned)
        )
        .first()
    )
    if cert is None or cert.donation is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    donor = db.get(User, cert.donor_id)
    hospital = db.query(HospitalProfile).filter(HospitalProfile.user_id == cert.hospital_id).first()
    return {
        "valid": cert.donation.verification_status == "verified",
        "certificate_number": cert.certificate_number,
        "donor_display_name": donor.name if donor else "Donor",
        "blood_group": cert.donation.blood_group,
        "hospital_name": hospital.hospital_name if hospital else "Hospital",
        "hospital_city": hospital.city if hospital else "",
        "donation_date": cert.donation.donation_date,
        "issued_at": cert.issued_at,
        "verification_status": cert.donation.verification_status,
        "is_demo": cert.donation.is_demo,
    }


STATUS_PRIORITY = {"in_stock": 2, "low": 1, "out": 0}
STATUS_LABELS = {"in_stock": "In stock", "low": "Low", "out": "Out"}


def public_availability(
    db: Session,
    city: str | None = None,
    blood_group: str | None = None,
) -> dict:
    """Return non-numeric blood stock status (In stock / Low / Out) from verified hospitals."""
    query = (
        db.query(BloodInventory, HospitalProfile)
        .join(HospitalProfile, HospitalProfile.user_id == BloodInventory.hospital_id)
        .filter(HospitalProfile.verification_status == "verified")
    )
    if city and city.strip():
        query = query.filter(func.lower(HospitalProfile.city) == city.strip().lower())
    if blood_group and blood_group.strip():
        query = query.filter(BloodInventory.blood_group == blood_group.strip())

    rows = query.order_by(HospitalProfile.city.asc(), BloodInventory.blood_group.asc()).all()

    city_rows = (
        db.query(HospitalProfile.city)
        .join(BloodInventory, BloodInventory.hospital_id == HospitalProfile.user_id)
        .filter(HospitalProfile.verification_status == "verified")
        .distinct()
        .order_by(HospitalProfile.city.asc())
        .all()
    )
    cities = [r[0] for r in city_rows]

    grouped: dict[tuple[str, str], dict] = {}
    hospitals_out = []

    for inv, hosp in rows:
        code, label = stock_status(inv.units, inv.low_threshold)
        hospitals_out.append(
            {
                "hospital_name": hosp.hospital_name,
                "city": hosp.city,
                "blood_group": inv.blood_group,
                "status": code,
                "status_label": label,
                "updated_at": inv.updated_at,
            }
        )
        key = (hosp.city, inv.blood_group)
        if key not in grouped:
            grouped[key] = {
                "city": hosp.city,
                "blood_group": inv.blood_group,
                "status": code,
                "status_label": label,
                "hospital_count": 1,
                "updated_at": inv.updated_at,
            }
        else:
            existing = grouped[key]
            existing["hospital_count"] += 1
            if STATUS_PRIORITY[code] > STATUS_PRIORITY[existing["status"]]:
                existing["status"] = code
                existing["status_label"] = STATUS_LABELS[code]
            if inv.updated_at > existing["updated_at"]:
                existing["updated_at"] = inv.updated_at

    return {
        "cities": cities,
        "summary": list(grouped.values()),
        "hospitals": hospitals_out,
    }
