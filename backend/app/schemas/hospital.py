from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import (
    BloodGroup,
    DonationStatus,
    HospitalResponseAction,
    RequestStatus,
    ResponseDecision,
    Urgency,
)


class HospitalSelfOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    hospital_name: str
    license_no: str
    address: str
    city: str
    lat: float | None = None
    lng: float | None = None
    contact_person: str
    verification_status: str


class HospitalProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=8, max_length=20)
    hospital_name: str | None = Field(default=None, min_length=2, max_length=160)
    license_no: str | None = Field(default=None, min_length=3, max_length=80)
    address: str | None = Field(default=None, min_length=5, max_length=400)
    city: str | None = Field(default=None, min_length=2, max_length=80)
    lat: float | None = None
    lng: float | None = None
    contact_person: str | None = Field(default=None, min_length=2, max_length=120)


class RequestCreate(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    blood_group: BloodGroup
    units: int = Field(ge=1, le=50)
    urgency: Urgency
    city: str = Field(min_length=2, max_length=80)
    area: str | None = Field(default=None, max_length=120)
    contact_info: str | None = Field(default=None, max_length=200)
    description: str = Field(min_length=5, max_length=2000)


class RequestStatusUpdate(BaseModel):
    status: RequestStatus
    note: str | None = Field(default=None, max_length=240)


class RespondIn(BaseModel):
    status: ResponseDecision
    share_location: bool = False


class ResponseStatusUpdate(BaseModel):
    status: HospitalResponseAction


class RequestOut(BaseModel):
    id: int
    title: str
    blood_group: str
    units: int
    urgency: str
    city: str
    area: str | None = None
    contact_info: str | None = None
    description: str
    status: str
    escalation_level: int = 0
    last_escalated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None
    hospital_name: str
    hospital_address: str | None = None
    hospital_city: str | None = None
    hospital_lat: float | None = None
    hospital_lng: float | None = None
    distance_km: float | None = None
    sharing_active: bool = False
    donor_last_lat: float | None = None
    donor_last_lng: float | None = None
    response_count: int
    accepted_count: int = 0
    my_response: str | None = None
    donor_days_since_last_verified_donation: int | None = None
    donor_recently_donated: bool = False
    donor_eligibility_reminder: str | None = None


class ResponseOut(BaseModel):
    id: int
    donor_id: int
    status: str
    escalation_level: int = 0
    last_escalated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None
    display_name: str
    blood_group: str
    area: str
    available: bool
    days_since_last_verified_donation: int | None = None
    recently_donated: bool = False
    eligibility_reminder: str | None = None
    reliability_score: float | None = None
    reliability_badge: str | None = None


class RequestEventOut(BaseModel):
    id: int
    event_type: str
    status_value: str | None = None
    description: str
    created_at: datetime


class RequestDetailOut(RequestOut):
    responses: list[ResponseOut] = []
    events: list[RequestEventOut] = []


class DonationCreateIn(BaseModel):
    donor_id: int
    request_id: int | None = None
    units: int = Field(default=1, ge=1, le=10)
    donation_date: date
    notes: str | None = Field(default=None, max_length=500)
    verify_now: bool = True

    @field_validator("donation_date")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Donation date cannot be in the future")
        return value


class DonationVerifyIn(BaseModel):
    status: DonationStatus
    notes: str | None = Field(default=None, max_length=500)


class InventoryItemIn(BaseModel):
    blood_group: BloodGroup
    units: int = Field(ge=0, le=10000)
    low_threshold: int = Field(default=5, ge=0, le=1000)
    note: str | None = Field(default=None, max_length=255)


class InventoryBulkUpdateIn(BaseModel):
    items: list[InventoryItemIn] = Field(min_length=1, max_length=8)


class InventoryItemOut(BaseModel):
    blood_group: str
    units: int
    low_threshold: int
    status: str
    status_label: str
    updated_at: datetime | None = None


class InventoryLogOut(BaseModel):
    id: int
    blood_group: str
    previous_units: int
    new_units: int
    low_threshold: int
    note: str | None = None
    created_at: datetime


class DonorFeedbackIn(BaseModel):
    punctuality: int = Field(ge=1, le=5)
    communication: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)


class DonorFeedbackOut(BaseModel):
    id: int
    donation_id: int
    request_id: int | None = None
    donor_id: int
    punctuality: int
    communication: int
    comment: str | None = None
    created_at: datetime
