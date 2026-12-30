from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.core.clock import utcnow

if TYPE_CHECKING:
    from app.models.chore import Chore, ChoreLog



class User(Base):
    __tablename__ = "users"

    # Columns
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="child")
    points_balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cash_earned: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    pin_code: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    # Relationships
    chores: Mapped[list["Chore"]] = relationship(
        "Chore", 
        back_populates="assigned_user", 
        cascade="all, delete-orphan",
    )
    chore_logs: Mapped[list["ChoreLog"]] = relationship(
        "ChoreLog",
        back_populates="user",
        cascade="all, delete-orphan",
    )
