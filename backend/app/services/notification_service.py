import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.user import User


def _parse_params(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None
    except (TypeError, ValueError):
        return None


def _serialize_notification(item: Notification) -> dict:
    return {
        "id": item.id,
        "type": item.type,
        "title": item.title,
        "message": item.message,
        "message_key": item.message_key,
        "message_params": _parse_params(item.message_params),
        "link": item.link,
        "request_id": item.request_id,
        "urgency": item.urgency,
        "is_demo": item.is_demo,
        "is_read": item.is_read,
        "created_at": item.created_at,
    }


def notify_user(
    db: Session,
    user_id: int,
    notif_type: str,
    title: str,
    message: str,
    link: str | None = None,
    *,
    request_id: int | None = None,
    urgency: str | None = None,
    event_key: str | None = None,
    actor_id: int | None = None,
    is_demo: bool = False,
    message_key: str | None = None,
    message_params: dict | None = None,
) -> Notification | None:
    """Create a notification unless it targets the triggering actor or duplicates an event."""
    if actor_id is not None and user_id == actor_id:
        return None
    if event_key:
        existing_db = (
            db.query(Notification.id)
            .filter(Notification.user_id == user_id, Notification.event_key == event_key)
            .first()
        )
        if existing_db is not None:
            return None
        for pending in db.new:
            if (
                isinstance(pending, Notification)
                and pending.user_id == user_id
                and pending.event_key == event_key
            ):
                return None

    item = Notification(
        user_id=user_id,
        type=notif_type,
        title=title[:140],
        message=message,
        message_key=(message_key or f"notif.{notif_type}")[:80],
        message_params=json.dumps(message_params) if message_params else None,
        link=link,
        request_id=request_id,
        urgency=urgency,
        event_key=event_key[:120] if event_key else None,
        is_demo=is_demo,
        is_read=False,
    )
    db.add(item)
    return item


def get_unread_count(db: Session, user: User) -> dict:
    count = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .count()
    )
    return {"unread_count": count}


def list_notifications(
    db: Session,
    user: User,
    limit: int = 20,
    offset: int = 0,
    unread_only: bool = False,
) -> dict:
    base = db.query(Notification).filter(Notification.user_id == user.id)
    if unread_only:
        base = base.filter(Notification.is_read.is_(False))
    total = base.count()
    items = (
        base.order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .count()
    )
    return {
        "unread_count": unread_count,
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [_serialize_notification(item) for item in items],
    }


def mark_read(db: Session, user: User, notification_id: int) -> dict:
    item = db.get(Notification, notification_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    if item.user_id != user.id:
        raise HTTPException(status_code=403, detail="You cannot access another user's notification")
    if not item.is_read:
        item.is_read = True
        db.commit()
        db.refresh(item)
    return _serialize_notification(item)


def mark_all_read(db: Session, user: User) -> dict:
    (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .update({"is_read": True}, synchronize_session=False)
    )
    db.commit()
    return {"ok": True}
