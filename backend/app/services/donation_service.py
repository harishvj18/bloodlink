import secrets
from datetime import date, datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.achievement import Achievement, DonorAchievement
from app.models.donation import Certificate, DonationRecord
from app.models.donor import DonorProfile
from app.models.emergency import EmergencyRequest
from app.models.feedback import DonorFeedback
from app.models.hospital import HospitalProfile
from app.models.location import DonorLocation
from app.models.user import User, utcnow
from app.services.notification_service import notify_user
from app.services.settings_service import get_cooldown_days

MILESTONES = [
    (1, "first_saver", "First Saver", "Completed your first verified blood donation.", "red"),
    (5, "bronze_donor", "Bronze Donor", "Reached 5 verified blood donations.", "amber"),
    (10, "silver_donor", "Silver Donor", "Reached 10 verified blood donations.", "slate"),
    (20, "gold_donor", "Gold Donor", "Reached 20 verified blood donations.", "yellow"),
    (50, "lifesaver_hero", "Lifesaver Hero", "Reached 50 verified blood donations.", "green"),
]


def ensure_achievements(db: Session) -> list[Achievement]:
    existing = {item.code: item for item in db.query(Achievement).all()}
    created = False
    for milestone, code, title, description, color in MILESTONES:
        if code not in existing:
            db.add(
                Achievement(
                    code=code,
                    title=title,
                    description=description,
                    milestone_donations=milestone,
                    badge_color=color,
                )
            )
            created = True
    if created:
        db.commit()
    return db.query(Achievement).order_by(Achievement.milestone_donations.asc()).all()


def verified_donation_count(db: Session, donor_id: int) -> int:
    return (
        db.query(DonationRecord)
        .filter(
            DonationRecord.donor_id == donor_id,
            DonationRecord.verification_status == "verified",
        )
        .count()
    )


def donor_cooldown_info(db: Session, donor_id: int, cooldown_days: int | None = None) -> dict:
    """Compute reminder status from the donor's latest verified donation record."""
    window_days = cooldown_days if cooldown_days is not None else get_cooldown_days(db)
    last_verified = (
        db.query(func.max(DonationRecord.donation_date))
        .filter(
            DonationRecord.donor_id == donor_id,
            DonationRecord.verification_status == "verified",
        )
        .scalar()
    )
    if last_verified is None:
        return {
            "last_verified_donation_date": None,
            "days_since_last_verified_donation": None,
            "recently_donated": False,
            "eligibility_reminder": None,
            "next_suggested_date": None,
            "cooldown_days": window_days,
        }
    days_since = max(0, (date.today() - last_verified).days)
    recently_donated = days_since < window_days
    return {
        "last_verified_donation_date": last_verified,
        "days_since_last_verified_donation": days_since,
        "recently_donated": recently_donated,
        "eligibility_reminder": "Recently donated: follow medical guidance" if recently_donated else None,
        "next_suggested_date": last_verified + timedelta(days=window_days),
        "cooldown_days": window_days,
    }


def sync_donor_achievements(db: Session, donor_id: int) -> list[DonorAchievement]:
    achievements = ensure_achievements(db)
    count = verified_donation_count(db, donor_id)
    already = {
        row.achievement_id
        for row in db.query(DonorAchievement).filter(DonorAchievement.donor_id == donor_id).all()
    }
    unlocked = []
    for achievement in achievements:
        if count >= achievement.milestone_donations and achievement.id not in already:
            record = DonorAchievement(donor_id=donor_id, achievement_id=achievement.id)
            db.add(record)
            unlocked.append(record)
            notify_user(
                db,
                donor_id,
                "achievement_unlocked",
                f"Achievement unlocked: {achievement.title}",
                f"You unlocked the {achievement.title} milestone ({achievement.milestone_donations} verified donation(s)).",
                "/donor/achievements",
                event_key=f"ach:{donor_id}:{achievement.code}",
            )
    return unlocked


def issue_certificate_for_donation(db: Session, donation: DonationRecord) -> Certificate:
    if donation.verification_status != "verified":
        raise HTTPException(status_code=400, detail="Certificates can only be issued for verified donations")
    existing = db.query(Certificate).filter(Certificate.donation_id == donation.id).first()
    if existing is not None:
        return existing
    suffix = secrets.token_hex(3).upper()
    cert_number = f"BL-{donation.donation_date.strftime('%Y%m%d')}-{donation.id:04d}-{suffix}"
    token = secrets.token_urlsafe(24)
    cert = Certificate(
        donation_id=donation.id,
        donor_id=donation.donor_id,
        hospital_id=donation.hospital_id,
        certificate_number=cert_number,
        verification_token=token,
        issued_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(cert)
    db.flush()
    notify_user(
        db,
        donation.donor_id,
        "certificate_ready",
        "Donation certificate available",
        f"Your digital certificate ({cert_number}) is ready to view and download.",
        "/donor/certificates",
        event_key=f"cert:{donation.id}",
        message_key="notif.certificate_ready",
        message_params={"certificate_number": cert_number},
    )
    return cert


def verify_or_reject_donation(
    db: Session,
    donation: DonationRecord,
    actor: User,
    status: str,
    notes: str | None = None,
) -> DonationRecord:
    if status not in ("pending", "verified", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid donation verification status")

    old_status = donation.verification_status
    donation.verification_status = status
    if notes is not None:
        donation.notes = notes.strip() or None

    if status == "verified":
        donation.verified_by = actor.id
        donation.verified_at = utcnow()
        donor_profile = db.query(DonorProfile).filter(DonorProfile.user_id == donation.donor_id).first()
        if donor_profile and (
            donor_profile.last_donation_date is None or donation.donation_date > donor_profile.last_donation_date
        ):
            donor_profile.last_donation_date = donation.donation_date
        db.flush()
        issue_certificate_for_donation(db, donation)
        sync_donor_achievements(db, donation.donor_id)
        if donation.request_id is not None:
            loc = (
                db.query(DonorLocation)
                .filter(
                    DonorLocation.request_id == donation.request_id,
                    DonorLocation.donor_id == donation.donor_id,
                )
                .first()
            )
            if loc is not None:
                loc.sharing_active = False
                loc.latitude = None
                loc.longitude = None
                loc.accuracy = None
                loc.updated_at = utcnow()
        if old_status != "verified":
            notify_user(
                db,
                donation.donor_id,
                "donation_verified",
                "Donation verified",
                f"Your donation ({donation.reference_code}) on {donation.donation_date} has been verified.",
                "/donor/donations",
                actor_id=actor.id,
                event_key=f"donation:{donation.id}:verified",
                message_key="notif.donation_verified",
                message_params={"reference_code": donation.reference_code},
            )
    elif status == "rejected":
        donation.verified_by = actor.id
        donation.verified_at = utcnow()
        if donation.certificate is not None:
            db.delete(donation.certificate)
        if old_status != "rejected":
            notify_user(
                db,
                donation.donor_id,
                "donation_rejected",
                "Donation record rejected",
                f"Donation record {donation.reference_code} was marked as rejected.",
                "/donor/donations",
                actor_id=actor.id,
                event_key=f"donation:{donation.id}:rejected",
            )

    db.commit()
    db.refresh(donation)
    return donation


def serialize_donation(db: Session, donation: DonationRecord) -> dict:
    donor = db.get(User, donation.donor_id)
    hospital_profile = (
        db.query(HospitalProfile).filter(HospitalProfile.user_id == donation.hospital_id).first()
    )
    request_title = None
    if donation.request_id:
        req = db.get(EmergencyRequest, donation.request_id)
        request_title = req.title if req else None
    cert = donation.certificate
    has_feedback = (
        db.query(DonorFeedback.id).filter(DonorFeedback.donation_id == donation.id).first() is not None
    )
    return {
        "id": donation.id,
        "donor_id": donation.donor_id,
        "donor_name": donor.name if donor else "Donor",
        "hospital_id": donation.hospital_id,
        "hospital_name": hospital_profile.hospital_name if hospital_profile else "Hospital",
        "hospital_city": hospital_profile.city if hospital_profile else "",
        "request_id": donation.request_id,
        "request_title": request_title,
        "blood_group": donation.blood_group,
        "units": donation.units,
        "donation_date": donation.donation_date,
        "verification_status": donation.verification_status,
        "reference_code": donation.reference_code,
        "notes": donation.notes,
        "verified_at": donation.verified_at,
        "is_demo": donation.is_demo,
        "certificate_id": cert.id if cert else None,
        "certificate_number": cert.certificate_number if cert else None,
        "feedback_submitted": has_feedback,
        "created_at": donation.created_at,
    }


def serialize_certificate(db: Session, cert: Certificate) -> dict:
    donation = cert.donation
    donor = db.get(User, cert.donor_id)
    hospital_profile = db.query(HospitalProfile).filter(HospitalProfile.user_id == cert.hospital_id).first()
    return {
        "id": cert.id,
        "donation_id": cert.donation_id,
        "certificate_number": cert.certificate_number,
        "verification_token": cert.verification_token,
        "donor_name": donor.name if donor else "Donor",
        "blood_group": donation.blood_group if donation else "",
        "hospital_name": hospital_profile.hospital_name if hospital_profile else "Hospital",
        "hospital_city": hospital_profile.city if hospital_profile else "",
        "donation_date": donation.donation_date,
        "issued_at": cert.issued_at,
        "is_demo": donation.is_demo if donation else False,
    }
