from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.user import utcnow


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, nullable=False, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String(255), nullable=False)
    milestone_donations = Column(Integer, unique=True, nullable=False)
    badge_color = Column(String(30), nullable=False, default="slate")


class DonorAchievement(Base):
    __tablename__ = "donor_achievements"
    __table_args__ = (UniqueConstraint("donor_id", "achievement_id", name="uq_donor_achievement"),)

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_id = Column(Integer, ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False)
    unlocked_at = Column(DateTime, nullable=False, default=utcnow)

    donor = relationship("User")
    achievement = relationship("Achievement")
