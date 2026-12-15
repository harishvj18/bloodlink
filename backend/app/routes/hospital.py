from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.rate_limit import extract_client_ip
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import BloodGroup
from app.schemas.donor import DonationOut, DonorPublicOut
from app.schemas.hospital import (
    DonationCreateIn,
    DonationVerifyIn,
    DonorFeedbackIn,
    DonorFeedbackOut,
    HospitalProfileUpdate,
    HospitalSelfOut,
    InventoryBulkUpdateIn,
    InventoryItemOut,
    InventoryLogOut,
    RequestCreate,
    RequestDetailOut,
    RequestOut,
    RequestStatusUpdate,
    ResponseOut,
    ResponseStatusUpdate,
)
from app.schemas.location import HospitalDonorLocationsOut
from app.services.feedback_service import create_donation_feedback
from app.services.hospital_service import (
    create_donation,
    create_request,
    get_donor_locations,
    get_donor_public_detail,
    get_request_detail,
    hospital_self,
    list_donations,
    list_requests,
    list_responses,
    search_donors,
    update_profile,
    update_request_status,
    update_response_status,
    verify_donation,
)
from app.services.inventory_service import (
    get_hospital_inventory,
    get_inventory_history,
    update_hospital_inventory,
)

router = APIRouter()


@router.get("/profile", response_model=HospitalSelfOut)
def get_profile(user: User = Depends(require_roles("hospital"))):
    return hospital_self(user)


@router.put("/profile", response_model=HospitalSelfOut)
def put_profile(
    data: HospitalProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return update_profile(db, user, data)


@router.get("/donors/search", response_model=list[DonorPublicOut])
def donors_search(
    blood_group: BloodGroup | None = None,
    city: str | None = None,
    area: str | None = None,
    available: bool | None = Query(default=None),
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    max_distance_km: float | None = Query(default=None, gt=0),
    hide_recent: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return search_donors(
        db,
        user,
        blood_group,
        city,
        area,
        available,
        lat,
        lng,
        max_distance_km,
        hide_recent,
    )


@router.get("/donors/{donor_id}", response_model=DonorPublicOut)
def donor_detail(
    donor_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return get_donor_public_detail(db, user, donor_id)


@router.post("/requests", response_model=RequestOut, status_code=201)
def post_request(
    data: RequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return create_request(db, user, data)


@router.get("/requests", response_model=list[RequestOut])
def get_requests(db: Session = Depends(get_db), user: User = Depends(require_roles("hospital"))):
    return list_requests(db, user)


@router.get("/requests/{request_id}", response_model=RequestDetailOut)
def get_request(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return get_request_detail(db, user, request_id)


@router.patch("/requests/{request_id}/status", response_model=RequestDetailOut)
def patch_request_status(
    request_id: int,
    data: RequestStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return update_request_status(db, user, request_id, data)


@router.get("/requests/{request_id}/responses", response_model=list[ResponseOut])
def get_responses(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return list_responses(db, user, request_id)


@router.patch("/requests/{request_id}/responses/{response_id}", response_model=RequestDetailOut)
def patch_response_status(
    request_id: int,
    response_id: int,
    data: ResponseStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return update_response_status(db, user, request_id, response_id, data)


@router.get("/requests/{request_id}/donor-locations", response_model=HospitalDonorLocationsOut)
def request_donor_locations(
    request_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return get_donor_locations(db, user, request_id)


@router.post("/donations", response_model=DonationOut, status_code=201)
def post_donation(
    data: DonationCreateIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return create_donation(db, user, data, client_ip=extract_client_ip(request))


@router.get("/donations", response_model=list[DonationOut])
def get_donations(db: Session = Depends(get_db), user: User = Depends(require_roles("hospital"))):
    return list_donations(db, user)


@router.patch("/donations/{donation_id}/verify", response_model=DonationOut)
def patch_donation_verify(
    donation_id: int,
    data: DonationVerifyIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return verify_donation(db, user, donation_id, data, client_ip=extract_client_ip(request))


@router.post("/donations/{donation_id}/feedback", response_model=DonorFeedbackOut, status_code=201)
def post_donation_feedback(
    donation_id: int,
    data: DonorFeedbackIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return create_donation_feedback(db, user, donation_id, data)


@router.get("/inventory", response_model=list[InventoryItemOut])
def read_inventory(db: Session = Depends(get_db), user: User = Depends(require_roles("hospital"))):
    return get_hospital_inventory(db, user)


@router.put("/inventory", response_model=list[InventoryItemOut])
def put_inventory(
    data: InventoryBulkUpdateIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("hospital")),
):
    return update_hospital_inventory(db, user, data.items)


@router.get("/inventory/history", response_model=list[InventoryLogOut])
def read_inventory_history(db: Session = Depends(get_db), user: User = Depends(require_roles("hospital"))):
    return get_inventory_history(db, user)
