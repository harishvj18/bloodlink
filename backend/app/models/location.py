from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class DonorLocation(Base):
    __tablename__ = "donor_locations"
    __table_args__ = (UniqueConstraint("request_id", "donor_id", name="uq_donor_location_req_donor"),)

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(
        Integer,
        ForeignKey("emergency_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    donor_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    accuracy = Column(Float, nullable=True)
    sharing_active = Column(Boolean, nullable=False, default=True, index=True)
    updated_at = Column(DateTime, nullable=False, default=utcnow)

    request = relationship("EmergencyRequest")
    donor = relationship("User")


class GeocodeCache(Base):
    __tablename__ = "geocode_cache"

    id = Column(Integer, primary_key=True, index=True)
    query_key = Column(String(255), unique=True, nullable=False, index=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow)
