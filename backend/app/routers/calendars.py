from datetime import date
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.logger import logger
from app.models.calendar import Calendar
from app.schemas.calendar import (
    CalendarCreate, CalendarResponse, CalendarUpdate, FeedEventsResponse, FeedProblem,
)
from app.services import feeds
from app.services.feeds import FeedError

router = APIRouter(prefix="/calendars", tags=["calendars"])

KIND_ORDER = {"family": 0, "person": 1, "category": 2, "feed": 3}
EDITABLE_KINDS = ("category", "feed")  # the others are managed automatically


def _present(calendar: Calendar) -> CalendarResponse:
    return CalendarResponse(
        id=calendar.id,
        name=calendar.user.name if calendar.user else calendar.name,  # people use their own name
        color=calendar.color,
        kind=calendar.kind,
        user_id=calendar.user_id,
        is_archived=calendar.is_archived,
    )


def _try_feed(url: str) -> None:
    """Download a feed now, so a bad address is caught when it is entered."""
    try:
        feeds.get_calendar(url)
    except FeedError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))


@router.get("/", response_model=List[CalendarResponse])
def list_calendars(include_archived: bool = False, db: Session = Depends(get_db)):
    query = db.query(Calendar).options(joinedload(Calendar.user))
    if not include_archived:
        query = query.filter(Calendar.is_archived.is_(False))
    calendars = sorted(query.all(), key=lambda c: (KIND_ORDER.get(c.kind, 99), c.id))
    return [_present(c) for c in calendars]


@router.post("/", response_model=CalendarResponse, status_code=status.HTTP_201_CREATED)
def create_calendar(body: CalendarCreate, db: Session = Depends(get_db)):
    if body.feed_url:
        _try_feed(body.feed_url)
        calendar = Calendar(kind="feed", name=body.name, color=body.color, feed_url=body.feed_url)
    else:
        calendar = Calendar(kind="category", name=body.name, color=body.color)
    db.add(calendar)
    db.commit()
    db.refresh(calendar)
    return _present(calendar)


@router.patch("/{calendar_id}", response_model=CalendarResponse)
def update_calendar(calendar_id: int, body: CalendarUpdate, db: Session = Depends(get_db)):
    calendar = db.get(Calendar, calendar_id)
    if calendar is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Calendar not found.")
    changes = body.model_dump(exclude_unset=True)
    if calendar.kind not in EDITABLE_KINDS and {"name", "is_archived"} & changes.keys():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This calendar is managed automatically. Only its color can change.",
        )
    if changes.get("feed_url"):
        if calendar.kind != "feed":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only connected calendars have an address.")
        _try_feed(changes["feed_url"])
    for field, value in changes.items():
        if value is not None:
            setattr(calendar, field, value)
    db.commit()
    db.refresh(calendar)
    return _present(calendar)


@router.get("/feeds/events", response_model=FeedEventsResponse)
def get_feed_events(start: date, end: date, db: Session = Depends(get_db)):
    """Events from every connected calendar for the dates on screen. One broken feed doesn't hide the rest."""
    if end < start or (end - start).days > 400:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid date range")
    events, errors = [], []
    for feed in db.query(Calendar).filter(Calendar.kind == "feed", Calendar.is_archived.is_(False)).all():
        try:
            events += feeds.expand(feeds.get_calendar(feed.feed_url), feed.id, feed.color, start, end)
        except FeedError as e:
            errors.append(FeedProblem(calendar_id=feed.id, message=str(e)))
        except Exception:
            logger.exception(f"Could not read the events from feed {feed.id}")
            errors.append(FeedProblem(calendar_id=feed.id, message="Couldn't read the events in that calendar."))
    return {"events": events, "errors": errors}
