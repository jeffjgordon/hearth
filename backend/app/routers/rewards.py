from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.logger import logger
from app.models.reward import Reward, RewardRedemption
from app.models.user import User
from app.schemas.reward import (
    RewardCreate,
    RewardResponse,
    RewardRedemptionCreate,
    RewardRedemptionUpdate,
    RewardRedemptionResponse,
)


router = APIRouter(prefix="/rewards", tags=["Rewards"])


def _get_reward(db: Session, reward_id: int) -> Reward:
    reward = db.get(Reward, reward_id)
    if reward is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reward not found.")
    return reward


def _set_archived(db: Session, reward_id: int, archived: bool) -> Reward:
    reward = _get_reward(db, reward_id)
    reward.is_archived = archived
    db.commit()
    db.refresh(reward)
    return reward


@router.get("/", response_model=List[RewardResponse])
def list_rewards(archived: bool = False, db: Session = Depends(get_db)):
    """The catalog. archived=true lists only archived rewards."""
    return db.query(Reward).filter(Reward.is_archived.is_(archived)).order_by(Reward.id).all()


@router.post("/", response_model=RewardResponse, status_code=status.HTTP_201_CREATED)
def create_reward(reward: RewardCreate, db: Session = Depends(get_db)):
    logger.info(f"Creating reward: {reward.title}, points_required: {reward.point_cost}")
    db_reward = Reward(**reward.model_dump())
    db.add(db_reward)
    db.commit()
    db.refresh(db_reward)
    logger.info(f"Reward created with ID: {db_reward.id}")
    return db_reward


@router.post("/request", response_model=RewardRedemptionResponse, status_code=status.HTTP_201_CREATED)
def request_reward(redemption_in: RewardRedemptionCreate, db: Session = Depends(get_db)):
    reward = db.query(Reward).filter(Reward.id == redemption_in.reward_id).first()
    if not reward:
        raise HTTPException(status_code=404, detail="Reward not found.")
    if reward.is_archived:
        raise HTTPException(status_code=409, detail="That reward is archived.")

    user = db.query(User).filter(User.id == redemption_in.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if user.points_balance < reward.point_cost:
        raise HTTPException(status_code=400, detail="Insufficient points balance to request this reward.")

    db_redemption = RewardRedemption(
        reward_id=redemption_in.reward_id,
        user_id=redemption_in.user_id,
        status="pending",
        requested_at=datetime.now(timezone.utc),
    )
    db.add(db_redemption)
    db.commit()
    db.refresh(db_redemption)

    logger.info(f"User {user.name} requested reward '{reward.title}'")
    return db_redemption


@router.get("/requests", response_model=List[RewardRedemptionResponse])
def list_reward_redemptions(db: Session = Depends(get_db)):
    logger.info("Listing all reward redemption requests")
    return db.query(RewardRedemption).order_by(RewardRedemption.requested_at.desc()).all()


@router.patch("/requests/{request_id}", response_model=RewardRedemptionResponse)
def review_redemption_request(request_id: int, update: RewardRedemptionUpdate, db: Session = Depends(get_db)):
    logger.info(f"Reviewing redemption request ID {request_id} with status {update.status}")
    redemption = db.query(RewardRedemption).filter(RewardRedemption.id == request_id).first()
    if not redemption:
        logger.error(f"Redemption request with ID {request_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Redemption request not found")

    reviewer = db.query(User).filter(User.id == update.reviewer_user_id).first()
    if not reviewer or reviewer.role.lower() not in ["adult", "parent"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only adults can approve or deny reward requests.")

    if redemption.status != "pending":  # a request is decided once, so points are never charged twice
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"This request was already {redemption.status}.")

    if update.status not in ["approved", "denied"]:
        logger.error(f"Invalid status '{update.status}' for redemption request ID {request_id}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")

    redemption.status = update.status
    redemption.resolved_at = datetime.now(timezone.utc)

    if update.status == "approved":
        user = db.query(User).filter(User.id == redemption.user_id).first()
        reward = db.query(Reward).filter(Reward.id == redemption.reward_id).first()

        if user and reward:
            if user.points_balance < reward.point_cost:
                logger.warning(f"User {user.id} has insufficient points for reward {reward.id} during approval")
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient points for approval")
            user.points_balance -= reward.point_cost
            logger.info(f"Deducted {reward.point_cost} points from user {user.id}. New balance: {user.points_balance}")

    db.commit()
    db.refresh(redemption)
    logger.info(f"Redemption request ID {request_id} updated to {update.status}")
    return redemption


@router.put("/{reward_id}", response_model=RewardResponse)
def update_reward(reward_id: int, reward_in: RewardCreate, db: Session = Depends(get_db)):
    reward = _get_reward(db, reward_id)
    pending = (
        db.query(RewardRedemption.id)
        .filter(RewardRedemption.reward_id == reward_id, RewardRedemption.status == "pending")
        .first()
    )
    if pending and reward_in.point_cost != reward.point_cost:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This reward has pending requests. Approve or deny them before changing its cost.",
        )
    for field, value in reward_in.model_dump().items():
        setattr(reward, field, value)
    db.commit()
    db.refresh(reward)
    return reward


@router.post("/{reward_id}/archive", response_model=RewardResponse)
def archive_reward(reward_id: int, db: Session = Depends(get_db)):
    return _set_archived(db, reward_id, True)


@router.post("/{reward_id}/restore", response_model=RewardResponse)
def restore_reward(reward_id: int, db: Session = Depends(get_db)):
    return _set_archived(db, reward_id, False)


@router.delete("/{reward_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reward(reward_id: int, db: Session = Depends(get_db)):
    reward = _get_reward(db, reward_id)
    if db.query(RewardRedemption.id).filter(RewardRedemption.reward_id == reward_id).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This reward has request history, so it can't be deleted. Archive it instead.",
        )
    db.delete(reward)
    db.commit()
