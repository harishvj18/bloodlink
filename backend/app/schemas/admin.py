from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import RequestStatus, UserStatus


class VerifyIn(BaseModel):
    action: Literal["approve", "reject"]


class AdminHospitalOut(BaseModel):
    id: int
    user_id: int
    hospital_name: str
    license_no: str
    address: str
    city: str
    contact_person: str
    verification_status: str
    email: str
    phone: str
    account_name: str
    account_status: str
    created_at: datetime


class AdminStatsOut(BaseModel):
    donors: int
    hospitals: int
    verified_hospitals: int
    pending_hospitals: int
    rejected_hospitals: int
    active_requests: int
    fulfilled_requests: int
    cancelled_requests: int
    total_requests: int
    responses: int
    verified_donations: int
    pending_donations: int
    certificates_issued: int


class AdminUserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    role: str
    status: str
    created_at: datetime
    detail: str | None = None


class UserStatusIn(BaseModel):
    status: UserStatus


class AdminRequestOut(BaseModel):
    id: int
    title: str
    hospital_id: int
    hospital_name: str
    blood_group: str
    units: int
    urgency: str
    city: str
    status: str
    escalation_level: int = 0
    last_escalated_at: datetime | None = None
    response_count: int
    created_at: datetime


class AdminRequestStatusIn(BaseModel):
    status: RequestStatus
    note: str | None = Field(default=None, max_length=240)


class CountBucket(BaseModel):
    label: str
    count: int


class DailyCountBucket(BaseModel):
    date: str
    count: int


class HeatmapPointOut(BaseModel):
    latitude: float
    longitude: float
    city: str
    count: int
    blood_groups: list[str]


class AdminAnalyticsOut(BaseModel):
    blood_group_distribution: list[CountBucket]
    request_status_distribution: list[CountBucket]
    request_urgency_distribution: list[CountBucket]
    hospital_verification_distribution: list[CountBucket]
    donation_status_distribution: list[CountBucket]
    requests_by_blood_group: list[CountBucket]
    requests_by_city: list[CountBucket]
    requests_per_day: list[DailyCountBucket]
    request_heatmap_points: list[HeatmapPointOut]
    avg_time_to_first_response_minutes: float | None = None
    avg_time_to_fulfilment_minutes: float | None = None
    fulfilment_rate_percent: float = 0.0
    includes_demo_data: bool = False
    recent_activity: list[dict]


class AnnouncementIn(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    message: str = Field(min_length=5, max_length=1000)
    target_role: Literal["all", "donor", "hospital"] = "all"


class PlatformSettingsOut(BaseModel):
    cooldown_days: int
    escalation_minutes: int


class PlatformSettingsUpdate(BaseModel):
    cooldown_days: int | None = Field(default=None, ge=1, le=365)
    escalation_minutes: int | None = Field(default=None, ge=1, le=1440)


class EscalationRunOut(BaseModel):
    checked: int
    escalated_count: int
    escalated_request_ids: list[int]
    newly_notified_donors: int


class OutboxItemOut(BaseModel):
    id: int
    donor_id: int
    donor_name: str
    request_id: int | None = None
    channel: str
    subject: str
    body: str
    status: str
    is_demo: bool
    created_at: datetime


class AuditLogOut(BaseModel):
    id: int
    actor_id: int | None = None
    actor_name: str | None = None
    actor_email: str | None = None
    action: str
    target_type: str
    target_id: int | None = None
    detail: str | None = None
    ip: str | None = None
    created_at: datetime
