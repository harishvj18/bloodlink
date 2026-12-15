from datetime import date, datetime

from pydantic import BaseModel


class PublicStatsOut(BaseModel):
    donors: int
    verified_hospitals: int
    active_requests: int
    verified_donations: int
    includes_demo_data: bool


class CertificateVerifyOut(BaseModel):
    valid: bool
    certificate_number: str
    donor_display_name: str
    blood_group: str
    hospital_name: str
    hospital_city: str
    donation_date: date
    issued_at: datetime
    verification_status: str
    is_demo: bool


class PublicAvailabilityCityGroupOut(BaseModel):
    city: str
    blood_group: str
    status: str
    status_label: str
    hospital_count: int
    updated_at: datetime


class PublicAvailabilityHospitalOut(BaseModel):
    hospital_name: str
    city: str
    blood_group: str
    status: str
    status_label: str
    updated_at: datetime


class PublicAvailabilityOut(BaseModel):
    cities: list[str]
    summary: list[PublicAvailabilityCityGroupOut]
    hospitals: list[PublicAvailabilityHospitalOut]
