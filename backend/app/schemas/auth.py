from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.common import BloodGroup


def validate_password_strength(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long")
    has_upper = any(ch.isupper() for ch in value)
    has_lower = any(ch.islower() for ch in value)
    has_digit = any(ch.isdigit() for ch in value)
    has_special = any(not ch.isalnum() for ch in value)
    if not (has_upper and has_lower and has_digit and has_special):
        raise ValueError(
            "Password must include uppercase, lowercase, a number, and a special character"
        )
    return value


class DonorRegister(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=8, max_length=20)
    password: str = Field(min_length=8, max_length=72)
    blood_group: BloodGroup
    city: str = Field(min_length=2, max_length=80)
    area: str = Field(min_length=2, max_length=120)
    address: str | None = Field(default=None, max_length=255)
    lat: float | None = None
    lng: float | None = None
    available: bool = True

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)


class HospitalRegister(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=8, max_length=20)
    password: str = Field(min_length=8, max_length=72)
    hospital_name: str = Field(min_length=2, max_length=160)
    license_no: str = Field(min_length=3, max_length=80)
    address: str = Field(min_length=5, max_length=400)
    city: str = Field(min_length=2, max_length=80)
    lat: float | None = None
    lng: float | None = None
    contact_person: str = Field(min_length=2, max_length=120)

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return validate_password_strength(value)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, value: str) -> str:
        return validate_password_strength(value)


class RefreshTokenIn(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=256)


class LogoutIn(BaseModel):
    refresh_token: str | None = None


class DonorProfileOut(BaseModel):
    blood_group: str
    city: str
    area: str
    address: str | None = None
    lat: float | None = None
    lng: float | None = None
    available: bool
    last_donation_date: date | None = None
    completion_percent: int


class HospitalProfileOut(BaseModel):
    id: int
    hospital_name: str
    license_no: str
    address: str
    city: str
    lat: float | None = None
    lng: float | None = None
    contact_person: str
    verification_status: str


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    phone: str
    role: str
    status: str
    created_at: datetime
    donor_profile: DonorProfileOut | None = None
    hospital_profile: HospitalProfileOut | None = None

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut
