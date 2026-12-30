from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.calendar import Calendar
from app.models.event import Event
from app.services.calendars import event_color

router = APIRouter(prefix="/events", tags=["events"])

LOCAL_KINDS = ("family", "person", "category")  # feeds are read-only and can't be chosen


class EventCreate(BaseModel):
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    calendar_ids: List[int] = Field(min_length=1)


class EventResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    calendar_ids: List[int]
    color: str


def _present(event: Event) -> EventResponse:
    return EventResponse(
        id=event.id,
        title=event.title,
        description=event.description,
        start_time=event.start_time,
        end_time=event.end_time,
        calendar_ids=sorted(c.id for c in event.calendars),
        color=event_color(event.calendars),
    )


def _calendars(db: Session, ids: List[int]) -> List[Calendar]:
    wanted = set(ids)
    found = db.query(Calendar).filter(Calendar.id.in_(wanted), Calendar.kind.in_(LOCAL_KINDS)).all()
    if len(found) != len(wanted):
        raise HTTPException(status_code=404, detail="Calendar not found.")
    return found


@router.get("/", response_model=List[EventResponse])
def get_events(db: Session = Depends(get_db)):
    return [_present(e) for e in db.query(Event).order_by(Event.start_time).all()]


@router.post("/", response_model=EventResponse)
def create_event(event_in: EventCreate, db: Session = Depends(get_db)):
    event = Event(**event_in.model_dump(exclude={"calendar_ids"}), calendars=_calendars(db, event_in.calendar_ids))
    db.add(event)
    db.commit()
    db.refresh(event)
    return _present(event)


@router.put("/{event_id}", response_model=EventResponse)
def update_event(event_id: int, event_in: EventCreate, db: Session = Depends(get_db)):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    for field, value in event_in.model_dump(exclude={"calendar_ids"}).items():
        setattr(event, field, value)
    event.calendars = _calendars(db, event_in.calendar_ids)
    db.commit()
    db.refresh(event)
    return _present(event)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    event = db.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(event)
    db.commit()
