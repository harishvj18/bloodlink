from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class OutboxMessage(Base):
    __tablename__ = "outbox"

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    request_id = Column(
        Integer,
        ForeignKey("emergency_requests.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    channel = Column(String(20), nullable=False, index=True)
    subject = Column(String(160), nullable=False)
    body = Column(Text, nullable=False)
    status = Column(String(24), nullable=False, default="demo", index=True)
    is_demo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)

    donor = relationship("User")
    request = relationship("EmergencyRequest")
