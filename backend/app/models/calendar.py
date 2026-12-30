from __future__ import annotations

from typing import TYPE_CHECKING, Optional
from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User

# An event can belong to several calendars
event_calendars = Table(
    "event_calendars",
    Base.metadata,
    Column("event_id", Integer, ForeignKey("events.id", ondelete="CASCADE"), primary_key=True),
    Column("calendar_id", Integer, ForeignKey("calendars.id", ondelete="CASCADE"), primary_key=True),
)


class Calendar(Base):
    __tablename__ = "calendars"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # null for people: their own name is used
    color: Mapped[str] = mapped_column(String(7), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # "family", "person", "category", or "feed"
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, unique=True
    )
    feed_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)  # secret: never returned by the API
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[Optional["User"]] = relationship("User")
