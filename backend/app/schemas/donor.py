from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import BloodGroup


class DonorProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=8, max_length=20)
    blood_group: BloodGroup | None = None
    city: str | None = Field(default=None, min_length=2, max_length=80)
    area: str | None = Field(default=None, min_length=2, max_length=120)
    address: str | None = Field(default=None, max_length=255)
    lat: float | None = None
    lng: float | None = None
    available: bool | None = None
    last_donation_date: date | None = None

    @field_validator("last_donation_date")
    @classmethod
    def not_in_future(cls, value: date | None) -> date | None:
        if value and value > date.today():
            raise ValueError("Last donation date cannot be in the future")
        return value


class AvailabilityUpdate(BaseModel):
    available: bool


class DonorSelfOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    blood_group: str
    city: str
    area: str
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    available: bool
    last_donation_date: date | None = None
    completion_percent: int
    verified_donations_count: int = 0
    last_verified_donation_date: date | None = None
    days_since_last_verified_donation: int | None = None
    recently_donated: bool = False
    eligibility_reminder: str | None = None
    next_suggested_date: date | None = None
    cooldown_days: int = 90
    reliability_score: float | None = None
    reliability_badge: str | None = None


class DonorPublicOut(BaseModel):
    donor_id: int
    display_name: str
    blood_group: str
    city: str
    area: str
    available: bool
    last_donation_date: date | None = None
    distance_km: float | None = None
    verified_donations_count: int = 0
    days_since_last_verified_donation: int | None = None
    recently_donated: bool = False
    eligibility_reminder: str | None = None
    reliability_score: float | None = None
    reliability_badge: str | None = None


class DonorResponseHistoryOut(BaseModel):
    id: int
    request_id: int
    request_title: str
    hospital_name: str
    blood_group: str
    units: int
    urgency: str
    city: str
    request_status: str
    response_status: str
    responded_at: datetime
    updated_at: datetime


class DonationOut(BaseModel):
    id: int
    donor_id: int
    donor_name: str
    hospital_id: int
    hospital_name: str
    hospital_city: str
    request_id: int | None = None
    request_title: str | None = None
    blood_group: str
    units: int
    donation_date: date
    verification_status: str
    reference_code: str
    notes: str | None = None
    verified_at: datetime | None = None
    is_demo: bool = False
    certificate_id: int | None = None
    certificate_number: str | None = None
    feedback_submitted: bool = False
    created_at: datetime


class CertificateOut(BaseModel):
    id: int
    donation_id: int
    certificate_number: str
    verification_token: str
    donor_name: str
    blood_group: str
    hospital_name: str
    hospital_city: str
    donation_date: date
    issued_at: datetime
    is_demo: bool = False


class AchievementItemOut(BaseModel):
    id: int
    code: str
    title: str
    description: str
    milestone_donations: int
    badge_color: str
    unlocked: bool
    unlocked_at: datetime | None = None


class AchievementSummaryOut(BaseModel):
    verified_donations_count: int
    unlocked_count: int
    total_count: int
    next_milestone: int | None = None
    achievements: list[AchievementItemOut]


class AlertPreferencesOut(BaseModel):
    alert_in_app: bool
    alert_email: bool
    alert_sms: bool
    alert_whatsapp: bool


class AlertPreferencesUpdate(BaseModel):
    alert_in_app: bool | None = None
    alert_email: bool | None = None
    alert_sms: bool | None = None
    alert_whatsapp: bool | None = None


class DonorFeedbackSummaryItemOut(BaseModel):
    id: int
    hospital_name: str
    punctuality: int
    communication: int
    comment: str | None = None
    is_demo: bool = False
    created_at: datetime


class DonorReliabilityOut(BaseModel):
    reliability_score: float | None = None
    reliability_badge: str | None = None
    feedback_count: int
    avg_punctuality: float | None = None
    avg_communication: float | None = None
    response_rate_percent: float | None = None
    feedback_items: list[DonorFeedbackSummaryItemOut]
