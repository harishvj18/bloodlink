from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class BloodInventory(Base):
    __tablename__ = "blood_inventory"
    __table_args__ = (UniqueConstraint("hospital_id", "blood_group", name="uq_inventory_hospital_group"),)

    id = Column(Integer, primary_key=True, index=True)
    hospital_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    blood_group = Column(String(3), nullable=False, index=True)
    units = Column(Integer, nullable=False, default=0)
    low_threshold = Column(Integer, nullable=False, default=5)
    updated_at = Column(DateTime, nullable=False, default=utcnow)

    hospital = relationship("User")


class BloodInventoryLog(Base):
    __tablename__ = "blood_inventory_logs"

    id = Column(Integer, primary_key=True, index=True)
    hospital_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    blood_group = Column(String(3), nullable=False, index=True)
    previous_units = Column(Integer, nullable=False)
    new_units = Column(Integer, nullable=False)
    low_threshold = Column(Integer, nullable=False)
    note = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)

    hospital = relationship("User", foreign_keys=[hospital_id])
    actor = relationship("User", foreign_keys=[actor_id])
