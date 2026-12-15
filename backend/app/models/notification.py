from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(40), nullable=False, index=True)
    title = Column(String(140), nullable=False)
    message = Column(Text, nullable=False)
    message_key = Column(String(80), nullable=True)
    message_params = Column(Text, nullable=True)
    link = Column(String(200), nullable=True)
    request_id = Column(
        Integer,
        ForeignKey("emergency_requests.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    urgency = Column(String(20), nullable=True, index=True)
    event_key = Column(String(120), nullable=True, index=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    is_read = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)

    user = relationship("User")
