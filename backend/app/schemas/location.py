from datetime import datetime

from pydantic import BaseModel, Field


class LocationShareIn(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    accuracy: float | None = Field(default=None, ge=0.0, le=100000.0)


class LocationStatusOut(BaseModel):
    request_id: int
    sharing_active: bool
    latitude: float | None = None
    longitude: float | None = None
    accuracy: float | None = None
    updated_at: datetime | None = None
    distance_km: float | None = None
    eta_minutes: int | None = None
    arrived_nearby: bool = False


class DonorLocationItemOut(BaseModel):
    donor_id: int
    display_name: str
    blood_group: str
    latitude: float
    longitude: float
    accuracy: float | None = None
    updated_at: datetime
    distance_km: float | None = None
    eta_minutes: int | None = None
    arrived_nearby: bool = False


class HospitalDonorStatusOut(BaseModel):
    donor_id: int
    display_name: str
    blood_group: str
    response_status: str
    sharing_status: str
    updated_at: datetime | None = None


class HospitalCoordinatesOut(BaseModel):
    hospital_name: str
    latitude: float | None = None
    longitude: float | None = None


class HospitalDonorLocationsOut(BaseModel):
    request_id: int
    request_status: str
    hospital: HospitalCoordinatesOut
    donors: list[DonorLocationItemOut]
    donor_statuses: list[HospitalDonorStatusOut] = []
