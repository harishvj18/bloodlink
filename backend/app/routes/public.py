from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.schemas.common import BloodGroup
from app.schemas.public import CertificateVerifyOut, PublicAvailabilityOut, PublicStatsOut
from app.services.public_service import public_availability, public_stats, verify_certificate_public
from app.utils.qr_pdf import generate_qr_png

router = APIRouter()


@router.get("/stats", response_model=PublicStatsOut)
def get_public_stats(db: Session = Depends(get_db)):
    return public_stats(db)


@router.get("/qr")
def get_public_qr(
    target: str = Query(default="/qr", max_length=200),
):
    safe_path = target if target.startswith("/") else "/qr"
    payload_url = f"{settings.FRONTEND_URL.rstrip('/')}{safe_path}"
    png_bytes = generate_qr_png(payload_url)
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": 'inline; filename="bloodlink-qr.png"'},
    )


@router.get("/certificates/verify/{code}", response_model=CertificateVerifyOut)
def verify_certificate(code: str, db: Session = Depends(get_db)):
    return verify_certificate_public(db, code)


@router.get("/availability", response_model=PublicAvailabilityOut)
def get_public_availability(
    city: str | None = Query(default=None),
    blood_group: BloodGroup | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return public_availability(db, city=city, blood_group=blood_group)
