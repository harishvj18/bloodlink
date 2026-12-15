from datetime import datetime

from pydantic import BaseModel


class NotificationOut(BaseModel):
    id: int
    type: str
    title: str
    message: str
    message_key: str | None = None
    message_params: dict | None = None
    link: str | None = None
    request_id: int | None = None
    urgency: str | None = None
    is_demo: bool = False
    is_read: bool
    created_at: datetime


class NotificationListOut(BaseModel):
    unread_count: int
    total: int
    limit: int
    offset: int
    items: list[NotificationOut]


class UnreadCountOut(BaseModel):
    unread_count: int
