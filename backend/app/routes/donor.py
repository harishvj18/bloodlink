from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.donor import (
    AchievementSummaryOut,
    AlertPreferencesOut,
    AlertPreferencesUpdate,
    AvailabilityUpdate,
    CertificateOut,
    DonationOut,
    DonorProfileUpdate,
    DonorReliabilityOut,
    DonorResponseHistoryOut,
    DonorSelfOut,
)
from app.schemas.hospital import RequestDetailOut, RequestOut, RespondIn
from app.schemas.location import LocationShareIn, LocationStatusOut
from app.services.donor_service import (
    donor_achievements,
    donor_certificates,
    donor_donations,
    donor_self,
    download_certificate_pdf,
    get_alert_preferences,
    get_donor_feedback_summary,
    get_request_detail,
    matching_requests,
    respond_to_request,
    response_history,
    set_availability,
    share_request_location,
    stop_request_location,
    update_alert_preferences,
    update_profile,
)

router = APIRouter()


@router.get("/profile", response_model=DonorSelfOut)
def get_profile(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return donor_self(db, user)


@router.put("/profile", response_model=DonorSelfOut)
def put_profile(
    data: DonorProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return update_profile(db, user, data)


@router.patch("/availability", response_model=DonorSelfOut)
def patch_availability(
    data: AvailabilityUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return set_availability(db, user, data)


@router.get("/requests", response_model=list[RequestOut])
def get_requests(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return matching_requests(db, user)


@router.get("/requests/{request_id}", response_model=RequestDetailOut)
def get_request_by_id(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return get_request_detail(db, user, request_id)


@router.post("/requests/{request_id}/respond", response_model=RequestOut)
def respond(
    request_id: int,
    data: RespondIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return respond_to_request(db, user, request_id, data)


@router.post("/requests/{request_id}/location", response_model=LocationStatusOut)
def post_request_location(
    request_id: int,
    data: LocationShareIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return share_request_location(db, user, request_id, data)


@router.post("/requests/{request_id}/location/stop", response_model=LocationStatusOut)
def post_stop_request_location(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return stop_request_location(db, user, request_id)


@router.get("/responses", response_model=list[DonorResponseHistoryOut])
def get_response_history(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return response_history(db, user)


@router.get("/donations", response_model=list[DonationOut])
def get_donations(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return donor_donations(db, user)


@router.get("/certificates", response_model=list[CertificateOut])
def get_certificates(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return donor_certificates(db, user)


@router.get("/certificates/{cert_id}/download")
def download_certificate(
    cert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    pdf_bytes, filename = download_certificate_pdf(db, user, cert_id, settings.FRONTEND_URL)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/achievements", response_model=AchievementSummaryOut)
def get_achievements(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return donor_achievements(db, user)


@router.get("/alert-preferences", response_model=AlertPreferencesOut)
def read_alert_preferences(user: User = Depends(require_roles("donor"))):
    return get_alert_preferences(user)


@router.patch("/alert-preferences", response_model=AlertPreferencesOut)
def patch_alert_preferences(
    data: AlertPreferencesUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("donor")),
):
    return update_alert_preferences(db, user, data)


@router.get("/feedback", response_model=DonorReliabilityOut)
def get_feedback(db: Session = Depends(get_db), user: User = Depends(require_roles("donor"))):
    return get_donor_feedback_summary(db, user)
