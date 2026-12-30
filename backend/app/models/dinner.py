from sqlalchemy import JSON, Column, Date, ForeignKey, Integer
from app.core.database import Base


class DinnerRotation(Base):
    """One version of t he order, in effect from `starts_on` (a Saturday) onward."""
    __tablename__ = "dinner_rotations"

    id = Column(Integer, primary_key=True, index=True)
    starts_on = Column(Date, nullable=False, unique=True)
    user_order = Column(JSON, nullable=False)  # [user_id, ...]; first picks on starts_on

class DinnerOverride(Base):
    """Someone other than the scheduled person is picking on this Saturday."""
    __tablename__ = "dinner_overrides"

    day = Column(Date, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
