from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.donation import DonationRecord
from app.models.emergency import EmergencyRequest, RequestResponse
from app.models.feedback import DonorFeedback
from app.models.hospital import HospitalProfile
from app.models.user import User
from app.schemas.hospital import DonorFeedbackIn

POSITIVE_RESPONSE_STATUSES = ("accepted", "contacted", "donation_confirmed")


def compute_donor_reliability(db: Session, donor_id: int) -> dict:
    feedback_rows = db.query(DonorFeedback).filter(DonorFeedback.donor_id == donor_id).all()
    feedback_count = len(feedback_rows)
    if feedback_count > 0:
        avg_punctuality = round(sum(f.punctuality for f in feedback_rows) / feedback_count, 2)
        avg_communication = round(sum(f.communication for f in feedback_rows) / feedback_count, 2)
        feedback_score = ((avg_punctuality + avg_communication) / 10.0) * 100.0
    else:
        avg_punctuality = None
        avg_communication = None
        feedback_score = None

    responses = db.query(RequestResponse).filter(RequestResponse.donor_id == donor_id).all()
    total_responses = len(responses)
    if total_responses > 0:
        positive = sum(1 for r in responses if r.status in POSITIVE_RESPONSE_STATUSES)
        response_rate = round((positive / total_responses) * 100.0, 1)
    else:
        response_rate = None

    if feedback_score is not None and response_rate is not None:
        reliability_score = round(0.7 * feedback_score + 0.3 * response_rate, 1)
    elif feedback_score is not None:
        reliability_score = round(feedback_score, 1)
    elif response_rate is not None:
        reliability_score = round(response_rate, 1)
    else:
        reliability_score = None

    if reliability_score is None:
        badge = None
    elif reliability_score >= 85.0 and feedback_count >= 1:
        badge = "Highly Reliable"
    elif reliability_score >= 70.0:
        badge = "Reliable"
    else:
        badge = "Standard"

    return {
        "reliability_score": reliability_score,
        "reliability_badge": badge,
        "feedback_count": feedback_count,
        "avg_punctuality": avg_punctuality,
        "avg_communication": avg_communication,
        "response_rate_percent": response_rate,
    }


def create_donation_feedback(
    db: Session,
    hospital_user: User,
    donation_id: int,
    data: DonorFeedbackIn,
) -> dict:
    if hospital_user.hospital_profile is None or hospital_user.hospital_profile.verification_status != "verified":
        raise HTTPException(status_code=403, detail="Only verified hospitals can submit feedback")

    donation = db.get(DonationRecord, donation_id)
    if donation is None:
        raise HTTPException(status_code=404, detail="Donation record not found")

    if donation.hospital_id != hospital_user.id:
        raise HTTPException(status_code=403, detail="Only the hospital tied to this donation can leave feedback")

    if donation.request_id is not None:
        req = db.get(EmergencyRequest, donation.request_id)
        if req is not None and req.hospital_id != hospital_user.id:
            raise HTTPException(status_code=403, detail="Only the hospital tied to this request can leave feedback")

    if donation.verification_status != "verified":
        raise HTTPException(status_code=400, detail="Feedback can only be submitted for verified donations")

    existing = db.query(DonorFeedback).filter(DonorFeedback.donation_id == donation.id).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Feedback has already been submitted for this donation")

    fb = DonorFeedback(
        donation_id=donation.id,
        request_id=donation.request_id,
        hospital_id=hospital_user.id,
        donor_id=donation.donor_id,
        punctuality=data.punctuality,
        communication=data.communication,
        comment=data.comment.strip() if data.comment and data.comment.strip() else None,
        is_demo=False,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {
        "id": fb.id,
        "donation_id": fb.donation_id,
        "request_id": fb.request_id,
        "donor_id": fb.donor_id,
        "punctuality": fb.punctuality,
        "communication": fb.communication,
        "comment": fb.comment,
        "created_at": fb.created_at,
    }


def donor_reliability_summary(db: Session, donor_id: int) -> dict:
    summary = compute_donor_reliability(db, donor_id)
    rows = (
        db.query(DonorFeedback, HospitalProfile.hospital_name)
        .outerjoin(HospitalProfile, HospitalProfile.user_id == DonorFeedback.hospital_id)
        .filter(DonorFeedback.donor_id == donor_id)
        .order_by(DonorFeedback.created_at.desc(), DonorFeedback.id.desc())
        .all()
    )
    summary["feedback_items"] = [
        {
            "id": fb.id,
            "hospital_name": hospital_name or "Hospital",
            "punctuality": fb.punctuality,
            "communication": fb.communication,
            "comment": fb.comment,
            "is_demo": fb.is_demo,
            "created_at": fb.created_at,
        }
        for fb, hospital_name in rows
    ]
    return summary
