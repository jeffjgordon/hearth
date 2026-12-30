from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.dinner import DinnerOverride, DinnerRotation
from app.services.dinner import SATURDAY, pick_for, saturdays, scheduled_for

router = APIRouter(prefix="/dinner", tags=["dinner"])


class RotationCreate(BaseModel):
    starts_on: date
    user_order: List[int] = Field(min_length=1)


class RotationResponse(RotationCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class OverrideCreate(BaseModel):
    user_id: int


class DinnerPick(BaseModel):
    day: date
    user_id: int            # who is actually picking
    scheduled_user_id: int  # who the rotation says (differs when someone is covering)
    is_override: bool


def _require_saturday(day: date):
    if day.weekday() != SATURDAY:
        raise HTTPException(status_code=422, detail="Dinner picks happen on Saturdays")


def _load(db: Session):
    rotations = db.query(DinnerRotation).order_by(DinnerRotation.starts_on).all()
    overrides = {o.day: o.user_id for o in db.query(DinnerOverride).all()}
    return rotations, overrides


@router.get("/", response_model=List[DinnerPick])
def get_picks(start: date, end: date, db: Session = Depends(get_db)):
    if end < start or (end - start).days > 400:
        raise HTTPException(status_code=422, detail="Invalid date range")
    rotations, overrides = _load(db)
    picks = []
    for day in saturdays(start, end):
        result = pick_for(day, rotations, overrides)
        if result:
            user_id, is_override = result
            picks.append(DinnerPick(
                day=day,
                user_id=user_id,
                scheduled_user_id=scheduled_for(day, rotations, overrides)[0],
                is_override=is_override,
            ))
    return picks


@router.get("/rotation", response_model=Optional[RotationResponse])
def get_rotation(db: Session = Depends(get_db)):
    """The newest order (the one to edit), or null if none has been set up."""
    return db.query(DinnerRotation).order_by(DinnerRotation.starts_on.desc()).first()


@router.post("/rotation", response_model=RotationResponse, status_code=201)
def save_rotation(body: RotationCreate, db: Session = Depends(get_db)):
    """Start a new order on a Saturday. Same starts_on again replaces that version."""
    _require_saturday(body.starts_on)
    if len(set(body.user_order)) != len(body.user_order):
        raise HTTPException(status_code=422, detail="Each person can appear only once")
    rotation = db.query(DinnerRotation).filter_by(starts_on=body.starts_on).first()
    if rotation:
        rotation.user_order = body.user_order
    else:
        rotation = DinnerRotation(starts_on=body.starts_on, user_order=body.user_order)
        db.add(rotation)
    db.commit()
    db.refresh(rotation)
    return rotation


@router.put("/{day}", response_model=DinnerPick)
def set_override(day: date, body: OverrideCreate, db: Session = Depends(get_db)):
    _require_saturday(day)
    rotations, overrides = _load(db)
    scheduled = scheduled_for(day, rotations, overrides)
    if scheduled is None:
        raise HTTPException(status_code=409, detail="No rotation is in effect on that date")
    if scheduled[0] == body.user_id:
        # Choosing the scheduled person just means "back to rotation".
        db.query(DinnerOverride).filter(DinnerOverride.day == day).delete()
        db.commit()
        return DinnerPick(day=day, user_id=body.user_id, scheduled_user_id=body.user_id, is_override=False)
    try:
        db.merge(DinnerOverride(day=day, user_id=body.user_id))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=404, detail="User not found")
    return DinnerPick(day=day, user_id=body.user_id, scheduled_user_id=scheduled[0], is_override=True)


@router.delete("/{day}", status_code=204)
def clear_override(day: date, db: Session = Depends(get_db)):
    db.query(DinnerOverride).filter(DinnerOverride.day == day).delete()
    db.commit()
