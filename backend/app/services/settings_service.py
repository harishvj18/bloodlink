from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.setting import PlatformSetting
from app.models.user import User, utcnow

COOLDOWN_KEY = "cooldown_days"
ESCALATION_KEY = "escalation_minutes"


def get_int_setting(db: Session, key: str, default: int) -> int:
    row = db.get(PlatformSetting, key)
    if row is None:
        return default
    try:
        return int(row.value)
    except (TypeError, ValueError):
        return default


def set_int_setting(db: Session, key: str, value: int, actor: User | None = None) -> int:
    row = db.get(PlatformSetting, key)
    now = utcnow()
    if row is None:
        row = PlatformSetting(
            key=key,
            value=str(value),
            updated_at=now,
            updated_by=actor.id if actor else None,
        )
        db.add(row)
    else:
        row.value = str(value)
        row.updated_at = now
        row.updated_by = actor.id if actor else None
    db.flush()
    return value


def get_cooldown_days(db: Session) -> int:
    return get_int_setting(db, COOLDOWN_KEY, settings.COOLDOWN_DAYS)


def get_escalation_minutes(db: Session) -> int:
    return get_int_setting(db, ESCALATION_KEY, settings.ESCALATION_MINUTES)


def get_platform_settings(db: Session) -> dict:
    return {
        "cooldown_days": get_cooldown_days(db),
        "escalation_minutes": get_escalation_minutes(db),
    }


def update_platform_settings(
    db: Session,
    actor: User,
    cooldown_days: int | None = None,
    escalation_minutes: int | None = None,
) -> dict:
    if cooldown_days is not None:
        set_int_setting(db, COOLDOWN_KEY, cooldown_days, actor)
    if escalation_minutes is not None:
        set_int_setting(db, ESCALATION_KEY, escalation_minutes, actor)
    db.commit()
    return get_platform_settings(db)
