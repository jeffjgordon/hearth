from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, false
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.core.clock import utcnow

if TYPE_CHECKING:
    from app.models.user import User


class Chore(Base):
    __tablename__ = "chores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    chore_type: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # "assigned" or "pool"
    frequency: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # "one-off", "daily", "weekly", "monthly"
    point_value: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    assigned_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    last_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    daily_limit: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # repeatable only: max per person per day; None = unlimited
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)

    # Relationships
    assigned_user: Mapped[Optional["User"]] = relationship(
        "User", back_populates="chores"
    )
    logs: Mapped[list["ChoreLog"]] = relationship(
        "ChoreLog", back_populates="chore", cascade="all, delete-orphan"
    )


class ChoreLog(Base):
    __tablename__ = "chore_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("chores.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, nullable=False
    )
    points_awarded: Mapped[int] = mapped_column(Integer, nullable=False)
    streak_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Relationships
    chore: Mapped["Chore"] = relationship("Chore", back_populates="logs")
    user: Mapped["User"] = relationship("User", back_populates="chore_logs")
