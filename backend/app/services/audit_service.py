from sqlalchemy.orm import Session

from app.models.security import AuditLog
from app.models.user import User


def log_audit(
    db: Session,
    *,
    actor_id: int | None,
    action: str,
    target_type: str,
    target_id: int | None = None,
    ip: str | None = None,
    detail: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        action=action[:60],
        target_type=target_type[:40],
        target_id=target_id,
        detail=detail[:255] if detail else None,
        ip=ip[:64] if ip else None,
    )
    db.add(entry)
    return entry


def list_audit_logs(
    db: Session,
    *,
    action: str | None = None,
    target_type: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict]:
    query = db.query(AuditLog, User.name, User.email).outerjoin(User, User.id == AuditLog.actor_id)
    if action:
        query = query.filter(AuditLog.action == action)
    if target_type:
        query = query.filter(AuditLog.target_type == target_type)
    rows = (
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": entry.id,
            "actor_id": entry.actor_id,
            "actor_name": actor_name,
            "actor_email": actor_email,
            "action": entry.action,
            "target_type": entry.target_type,
            "target_id": entry.target_id,
            "detail": entry.detail,
            "ip": entry.ip,
            "created_at": entry.created_at,
        }
        for entry, actor_name, actor_email in rows
    ]
