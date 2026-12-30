from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logger import logger
from app.models.chore import Chore, ChoreLog
from app.models.user import User
from app.schemas.chore import ChoreComplete, ChoreCreate, ChoreLogResponse, ChoreResponse
from app.services.chores import (
    at_daily_limit, completions_on, current_streak, is_done, points_for, streak_if_completed, today,
)

router = APIRouter(prefix="/chores", tags=["chores"])

HISTORY = timedelta(days=400)  # how far back streaks look


def _get_chore(db: Session, chore_id: int) -> Chore:
    chore = db.get(Chore, chore_id)
    if chore is None:
        logger.warning(f"Chore with ID {chore_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Chore with ID {chore_id} not found.")
    return chore


def _check_assignee(db: Session, user_id: Optional[int]) -> None:
    if user_id and db.get(User, user_id) is None:
        logger.warning(f"Assigned user with ID {user_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Assigned user with ID {user_id} not found.")


def _completions(db: Session, user_id: int, chore_ids: List[int]) -> dict:
    """One person's recent completion times, grouped by chore id."""
    rows = (
        db.query(ChoreLog.chore_id, ChoreLog.completed_at)
        .filter(
            ChoreLog.user_id == user_id,
            ChoreLog.chore_id.in_(chore_ids),
            ChoreLog.completed_at >= datetime.now(timezone.utc) - HISTORY,
        )
        .all()
    )
    grouped = defaultdict(list)
    for chore_id, completed_at in rows:
        grouped[chore_id].append(completed_at)
    return grouped


def _present(chore: Chore, moments: List[datetime], today_: date) -> ChoreResponse:
    """The chore as one person sees it: streak, bonus, and whether they can do it now."""
    done_today = completions_on(moments, today_)
    return ChoreResponse.model_validate(chore).model_copy(update={
        "completions_today": done_today,
        "streak_count": current_streak(chore.frequency, moments, today_),
        "next_points": points_for(chore.point_value, streak_if_completed(chore.frequency, moments, today_)),
        "can_complete": not at_daily_limit(chore, done_today),
    })


def _set_archived(db: Session, chore_id: int, archived: bool) -> Chore:
    chore = _get_chore(db, chore_id)
    chore.is_archived = archived
    db.commit()
    db.refresh(chore)
    return chore


@router.post("/", response_model=ChoreResponse, status_code=status.HTTP_201_CREATED)
def create_chore(chore_in: ChoreCreate, db: Session = Depends(get_db)):
    logger.info(f"Creating chore with title: {chore_in.title}")
    _check_assignee(db, chore_in.assigned_user_id)
    db_chore = Chore(**chore_in.model_dump())
    db.add(db_chore)
    db.commit()
    db.refresh(db_chore)
    logger.info(f"Chore created with ID: {db_chore.id}")
    return db_chore


@router.get("/", response_model=List[ChoreResponse])
def list_chores(
    skip: int = 0,
    limit: int = 100,
    assigned_user_id: Optional[int] = None,
    chore_type: Optional[str] = None,
    user_id: Optional[int] = None,  # whose streaks and limits to show
    archived: bool = False,         # true: only archived chores
    db: Session = Depends(get_db),
):
    logger.info(f"Fetching chores with offset={skip} and limit={limit}")
    query = db.query(Chore).filter(Chore.is_archived.is_(archived)).order_by(Chore.id)
    if assigned_user_id is not None:
        query = query.filter(Chore.assigned_user_id == assigned_user_id)
    if chore_type is not None:
        query = query.filter(Chore.chore_type == chore_type)

    today_ = today()
    chores = query.offset(skip).limit(limit).all()
    if not archived:  # chores that are already done for now are hidden from the active list
        chores = [c for c in chores if not is_done(c.frequency, c.last_completed_at, today_)]
    moments = _completions(db, user_id, [c.id for c in chores]) if user_id else {}

    logger.info(f"Fetched {len(chores)} chores")
    return [_present(c, moments.get(c.id, []), today_) for c in chores]


@router.get("/{chore_id}", response_model=ChoreResponse)
def get_chore(chore_id: int, db: Session = Depends(get_db)):
    return _get_chore(db, chore_id)


@router.put("/{chore_id}", response_model=ChoreResponse)
def update_chore(chore_id: int, chore_in: ChoreCreate, db: Session = Depends(get_db)):
    logger.info(f"Updating chore with ID: {chore_id}")
    chore = _get_chore(db, chore_id)
    _check_assignee(db, chore_in.assigned_user_id)
    for field, value in chore_in.model_dump(exclude_unset=True).items():
        setattr(chore, field, value)
    if chore.chore_type == "pool":
        chore.assigned_user_id = None  # a shared chore belongs to nobody
    db.commit()
    db.refresh(chore)
    return chore


@router.post("/{chore_id}/archive", response_model=ChoreResponse)
def archive_chore(chore_id: int, db: Session = Depends(get_db)):
    return _set_archived(db, chore_id, True)


@router.post("/{chore_id}/restore", response_model=ChoreResponse)
def restore_chore(chore_id: int, db: Session = Depends(get_db)):
    return _set_archived(db, chore_id, False)


@router.delete("/{chore_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chore(chore_id: int, db: Session = Depends(get_db)):
    chore = _get_chore(db, chore_id)
    if db.query(ChoreLog.id).filter(ChoreLog.chore_id == chore_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This chore has history, so it can't be deleted. Archive it instead.",
        )
    db.delete(chore)
    db.commit()
    logger.info(f"Chore with ID {chore_id} deleted")


@router.post("/{chore_id}/complete", response_model=ChoreLogResponse, status_code=status.HTTP_201_CREATED)
def complete_chore(chore_id: int, completion_in: ChoreComplete, db: Session = Depends(get_db)):
    logger.info(f"Completing chore with ID: {chore_id} for user ID: {completion_in.user_id}")
    chore = _get_chore(db, chore_id)

    user = db.query(User).filter(User.id == completion_in.user_id).first()
    if not user:
        logger.warning(f"User with ID {completion_in.user_id} not found for chore completion")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {completion_in.user_id} not found.",
        )

    if chore.is_archived:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This chore is archived.")

    today_ = today()
    moments = _completions(db, user.id, [chore.id])[chore.id]
    if is_done(chore.frequency, chore.last_completed_at, today_):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This chore is already done.")
    if at_daily_limit(chore, completions_on(moments, today_)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Daily limit reached for this chore.")

    streak = streak_if_completed(chore.frequency, moments, today_)
    points = points_for(chore.point_value, streak)

    db_chore_log = ChoreLog(chore_id=chore_id, user_id=user.id, points_awarded=points, streak_count=streak)
    db.add(db_chore_log)
    user.points_balance += points
    chore.last_completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(db_chore_log)
    logger.info(f"Chore {chore_id} completed by user {user.id}: {points} points, streak {streak}")
    return db_chore_log
