from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.session import Base


class HospitalProfile(Base):
    __tablename__ = "hospital_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    hospital_name = Column(String(160), nullable=False)
    license_no = Column(String(80), nullable=False)
    address = Column(Text, nullable=False)
    city = Column(String(80), nullable=False, index=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    contact_person = Column(String(120), nullable=False)
    verification_status = Column(String(20), nullable=False, default="pending", index=True)

    user = relationship("User", back_populates="hospital_profile")
