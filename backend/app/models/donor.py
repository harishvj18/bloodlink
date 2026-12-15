from sqlalchemy import Boolean, Column, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class DonorProfile(Base):
    __tablename__ = "donor_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    blood_group = Column(String(3), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    area = Column(String(120), nullable=False)
    address = Column(String(255), nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    available = Column(Boolean, nullable=False, default=True)
    last_donation_date = Column(Date, nullable=True)
    alert_in_app = Column(Boolean, nullable=False, default=True)
    alert_email = Column(Boolean, nullable=False, default=False)
    alert_sms = Column(Boolean, nullable=False, default=False)
    alert_whatsapp = Column(Boolean, nullable=False, default=False)

    user = relationship("User", back_populates="donor_profile")
