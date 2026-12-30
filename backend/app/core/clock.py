# app/core/clock.py
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Naive UTC, matching how timestamps are already stored."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
