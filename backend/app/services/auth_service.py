from datetime import timedelta
import math

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.donor import DonorProfile
from app.models.hospital import HospitalProfile
from app.models.security import RefreshToken
from app.models.user import User, utcnow
from app.schemas.auth import DonorRegister, HospitalRegister, LoginRequest
from app.services.audit_service import log_audit
from app.services.notification_service import notify_user
from app.services.serializers import serialize_user


def _email_taken(db: Session, email: str) -> bool:
    return db.query(User).filter(User.email == email).first() is not None


def _issue_session(db: Session, user: User) -> dict:
    raw_refresh = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            revoked=False,
        )
    )
    db.commit()
    db.refresh(user)
    return {
        "access_token": create_access_token(user.id, user.role),
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


def register_donor(db: Session, data: DonorRegister) -> dict:
    email = data.email.lower()
    if _email_taken(db, email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        name=data.name.strip(),
        email=email,
        phone=data.phone.strip(),
        password_hash=hash_password(data.password),
        role="donor",
        status="active",
    )
    db.add(user)
    db.flush()
    db.add(
        DonorProfile(
            user_id=user.id,
            blood_group=data.blood_group,
            city=data.city.strip(),
            area=data.area.strip(),
            address=data.address.strip() if data.address else None,
            lat=data.lat,
            lng=data.lng,
            available=data.available,
        )
    )
    notify_user(
        db,
        user.id,
        "welcome",
        "Welcome to BloodLink",
        "Complete your profile and manage your availability to receive matching emergency requests.",
        "/donor/profile",
    )
    db.flush()
    return _issue_session(db, user)


def register_hospital(db: Session, data: HospitalRegister) -> dict:
    email = data.email.lower()
    if _email_taken(db, email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        name=data.name.strip(),
        email=email,
        phone=data.phone.strip(),
        password_hash=hash_password(data.password),
        role="hospital",
        status="active",
    )
    db.add(user)
    db.flush()
    db.add(
        HospitalProfile(
            user_id=user.id,
            hospital_name=data.hospital_name.strip(),
            license_no=data.license_no.strip(),
            address=data.address.strip(),
            city=data.city.strip(),
            lat=data.lat,
            lng=data.lng,
            contact_person=data.contact_person.strip(),
            verification_status="pending",
        )
    )
    notify_user(
        db,
        user.id,
        "verification_pending",
        "Verification submitted",
        "Your hospital registration is pending administrator review.",
        "/hospital/verification",
    )
    admins = db.query(User).filter(User.role == "admin", User.status == "active").all()
    for admin in admins:
        notify_user(
            db,
            admin.id,
            "hospital_registered",
            "New hospital awaiting verification",
            f"{data.hospital_name.strip()} ({data.city.strip()}) submitted verification details.",
            "/admin/hospitals",
        )
    db.flush()
    return _issue_session(db, user)


def login(db: Session, data: LoginRequest, client_ip: str | None = None) -> dict:
    email = data.email.lower()
    user = db.query(User).filter(User.email == email).first()
    now = utcnow()

    if user is not None and user.locked_until is not None:
        if user.locked_until > now:
            rem_min = max(1, math.ceil((user.locked_until - now).total_seconds() / 60))
            log_audit(
                db,
                actor_id=user.id,
                action="login_locked",
                target_type="user",
                target_id=user.id,
                ip=client_ip,
                detail=f"Blocked login while locked ({rem_min}m remaining)",
            )
            db.commit()
            raise HTTPException(
                status_code=423,
                detail=f"Account is locked after repeated failed logins. Try again in {rem_min} minute(s).",
            )
        user.failed_login_attempts = 0
        user.locked_until = None

    if user is None or not verify_password(data.password, user.password_hash):
        if user is not None:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            if user.failed_login_attempts >= settings.ACCOUNT_LOCKOUT_MAX_ATTEMPTS:
                user.locked_until = now + timedelta(minutes=settings.ACCOUNT_LOCKOUT_MINUTES)
                log_audit(
                    db,
                    actor_id=user.id,
                    action="login_locked",
                    target_type="user",
                    target_id=user.id,
                    ip=client_ip,
                    detail=f"Locked for {settings.ACCOUNT_LOCKOUT_MINUTES}m after {user.failed_login_attempts} failed attempts",
                )
                db.commit()
                raise HTTPException(
                    status_code=423,
                    detail=f"Account locked for {settings.ACCOUNT_LOCKOUT_MINUTES} minutes after {settings.ACCOUNT_LOCKOUT_MAX_ATTEMPTS} failed login attempts.",
                )
            log_audit(
                db,
                actor_id=user.id,
                action="login_failed",
                target_type="user",
                target_id=user.id,
                ip=client_ip,
                detail=f"Invalid password (attempt {user.failed_login_attempts})",
            )
            db.commit()
        else:
            log_audit(
                db,
                actor_id=None,
                action="login_failed",
                target_type="user",
                target_id=None,
                ip=client_ip,
                detail=f"Unknown email: {email}",
            )
            db.commit()
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if user.status != "active":
        raise HTTPException(status_code=403, detail="This account is suspended")

    user.failed_login_attempts = 0
    user.locked_until = None
    return _issue_session(db, user)


def refresh_session(db: Session, raw_refresh_token: str) -> dict:
    token_hash = hash_refresh_token(raw_refresh_token)
    record = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    now = utcnow()
    if record is None or record.expires_at <= now:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    if record.revoked:
        # Token reuse detection: revoke all active tokens for this user
        (
            db.query(RefreshToken)
            .filter(RefreshToken.user_id == record.user_id, RefreshToken.revoked.is_(False))
            .update({"revoked": True, "revoked_at": now}, synchronize_session=False)
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Refresh token has been revoked")

    user = db.get(User, record.user_id)
    if user is None or user.status != "active":
        raise HTTPException(status_code=401, detail="Account is not active")

    record.revoked = True
    record.revoked_at = now
    db.flush()
    return _issue_session(db, user)


def logout_session(db: Session, raw_refresh_token: str | None) -> dict:
    if raw_refresh_token:
        token_hash = hash_refresh_token(raw_refresh_token)
        record = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
        if record is not None and not record.revoked:
            record.revoked = True
            record.revoked_at = utcnow()
            db.commit()
    return {"ok": True}


def change_password(db: Session, user: User, current_password: str, new_password: str) -> dict:
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(new_password)
    db.commit()
    return {"ok": True}
