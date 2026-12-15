from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class DonationRecord(Base):
    __tablename__ = "donation_records"

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    hospital_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    request_id = Column(Integer, ForeignKey("emergency_requests.id", ondelete="SET NULL"), nullable=True, index=True)
    blood_group = Column(String(3), nullable=False, index=True)
    units = Column(Integer, nullable=False, default=1)
    donation_date = Column(Date, nullable=False)
    verification_status = Column(String(20), nullable=False, default="pending", index=True)
    reference_code = Column(String(40), unique=True, nullable=False, index=True)
    notes = Column(Text, nullable=True)
    verified_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)

    donor = relationship("User", foreign_keys=[donor_id])
    hospital = relationship("User", foreign_keys=[hospital_id])
    verifier = relationship("User", foreign_keys=[verified_by])
    request = relationship("EmergencyRequest")
    certificate = relationship(
        "Certificate",
        back_populates="donation",
        uselist=False,
        cascade="all, delete-orphan",
    )


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    donation_id = Column(
        Integer,
        ForeignKey("donation_records.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    hospital_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    certificate_number = Column(String(50), unique=True, nullable=False, index=True)
    verification_token = Column(String(64), unique=True, nullable=False, index=True)
    issued_at = Column(DateTime, nullable=False, default=utcnow)

    donation = relationship("DonationRecord", back_populates="certificate")
    donor = relationship("User", foreign_keys=[donor_id])
    hospital = relationship("User", foreign_keys=[hospital_id])
