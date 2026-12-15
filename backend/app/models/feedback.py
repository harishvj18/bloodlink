from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class DonorFeedback(Base):
    __tablename__ = "donor_feedback"

    id = Column(Integer, primary_key=True, index=True)
    donation_id = Column(
        Integer,
        ForeignKey("donation_records.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    request_id = Column(
        Integer,
        ForeignKey("emergency_requests.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    hospital_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    donor_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    punctuality = Column(Integer, nullable=False)
    communication = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)

    donation = relationship("DonationRecord")
    hospital = relationship("User", foreign_keys=[hospital_id])
    donor = relationship("User", foreign_keys=[donor_id])
