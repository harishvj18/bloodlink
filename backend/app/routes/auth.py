from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.rate_limit import enforce_auth_rate_limit
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    DonorRegister,
    HospitalRegister,
    LoginRequest,
    LogoutIn,
    PasswordChangeIn,
    RefreshTokenIn,
    TokenResponse,
    UserOut,
)
from app.services.auth_service import (
    change_password,
    login,
    logout_session,
    refresh_session,
    register_donor,
    register_hospital,
)
from app.services.serializers import serialize_user

router = APIRouter()


@router.post("/register/donor", response_model=TokenResponse, status_code=201)
def register_donor_route(
    data: DonorRegister,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_auth_rate_limit(
        "register", request, data.email, settings.REGISTER_RATE_LIMIT_PER_MINUTE
    )
    return register_donor(db, data)


@router.post("/register/hospital", response_model=TokenResponse, status_code=201)
def register_hospital_route(
    data: HospitalRegister,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_auth_rate_limit(
        "register", request, data.email, settings.REGISTER_RATE_LIMIT_PER_MINUTE
    )
    return register_hospital(db, data)


@router.post("/login", response_model=TokenResponse)
def login_route(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    client_ip = enforce_auth_rate_limit(
        "login", request, data.email, settings.LOGIN_RATE_LIMIT_PER_MINUTE
    )
    return login(db, data, client_ip=client_ip)


@router.post("/refresh", response_model=TokenResponse)
def refresh_route(data: RefreshTokenIn, db: Session = Depends(get_db)):
    return refresh_session(db, data.refresh_token)


@router.post("/logout")
def logout_route(data: LogoutIn | None = None, db: Session = Depends(get_db)):
    return logout_session(db, data.refresh_token if data else None)


@router.get("/me", response_model=UserOut)
def me_route(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.patch("/password")
def change_password_route(
    data: PasswordChangeIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return change_password(db, user, data.current_password, data.new_password)
