from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class EmergencyRequest(Base):
    __tablename__ = "emergency_requests"

    id = Column(Integer, primary_key=True, index=True)
    hospital_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(140), nullable=False)
    blood_group = Column(String(3), nullable=False, index=True)
    units = Column(Integer, nullable=False)
    urgency = Column(String(20), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    area = Column(String(120), nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    contact_info = Column(String(200), nullable=True)
    description = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="open", index=True)
    escalation_level = Column(Integer, nullable=False, default=0)
    last_escalated_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow)

    hospital = relationship("User")
    responses = relationship(
        "RequestResponse",
        back_populates="request",
        cascade="all, delete-orphan",
    )
    events = relationship(
        "RequestEvent",
        back_populates="request",
        cascade="all, delete-orphan",
        order_by="RequestEvent.created_at.asc()",
    )


class RequestResponse(Base):
    __tablename__ = "request_responses"
    __table_args__ = (UniqueConstraint("request_id", "donor_id", name="uq_request_donor"),)

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(
        Integer,
        ForeignKey("emergency_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(24), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow)

    request = relationship("EmergencyRequest", back_populates="responses")
    donor = relationship("User")


class RequestEvent(Base):
    __tablename__ = "request_events"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(
        Integer,
        ForeignKey("emergency_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(40), nullable=False)
    status_value = Column(String(32), nullable=True)
    description = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)

    request = relationship("EmergencyRequest", back_populates="events")
    actor = relationship("User")
