from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.logger import logger
from app.models.user import User
from app.models.calendar import Calendar
from app.services.calendars import new_person_calendar
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserPinVerify
from app.core.security import check_pin, hash_pin


PIN_ROLES = ("adult", "parent")  # roles that must have a PIN

router = APIRouter(
    prefix="/users",
    tags=["users"],
)

def _commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That username is already taken.")

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user_in: UserCreate, db: Session = Depends(get_db)):
    user_data = user_in.model_dump()
    if not user_data.get("username"):
        user_data["username"] = user_data["name"].lower().replace(" ", "_")
    if user_data.get("role") in PIN_ROLES and not user_data.get("pin_code"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Adult profiles need a PIN.")
    if user_data.get("pin_code"):
        user_data["pin_code"] = hash_pin(user_data["pin_code"])

    used_colors = [color for (color,) in db.query(Calendar.color).all()]

    db_user = User(**user_data)
    db.add(db_user)
    db.add(new_person_calendar(db_user, used_colors))
    _commit(db)
    db.refresh(db_user)
    return db_user

@router.get("/", response_model=List[UserResponse])
def read_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    logger.info(f"Fetching users with offset={skip} and limit={limit}")
    users = db.query(User).offset(skip).limit(limit).all()
    logger.info(f"Fetched {len(users)} users")
    return users

@router.get("/{user_id}", response_model=UserResponse)
def read_user(user_id: int, db: Session = Depends(get_db)):
    logger.info(f"Fetching user with ID: {user_id}")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"User with ID {user_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )
    logger.info(f"User fetched: {user.username}")
    return user

@router.put("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_in: UserUpdate, db: Session = Depends(get_db)):
    logger.info(f"Updating user with ID: {user_id}")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"User with ID {user_id} not found for update")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    changes = user_in.model_dump(exclude_unset=True)
    if changes.get("pin_code"):
        changes["pin_code"] = hash_pin(changes["pin_code"])
    else:
        changes.pop("pin_code", None)  # a PIN can be changed here, but not cleared
    for field, value in changes.items():
        setattr(user, field, value)

    _commit(db)
    db.refresh(user)
    logger.info(f"User with ID {user_id} updated successfully")
    return user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    logger.info(f"Deleting user with ID: {user_id}")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"User with ID {user_id} not found for deletion")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    db.delete(user)
    db.commit()
    logger.info(f"User with ID {user_id} deleted successfully")

@router.post("/{user_id}/verify-pin", status_code=status.HTTP_200_OK)
def verify_user_pin(user_id: int, verify_in: UserPinVerify, db: Session = Depends(get_db)):
    logger.info(f"Verifying PIN for user ID: {user_id}")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        logger.warning(f"User with ID {user_id} not found for PIN verification")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found.",
        )

    if not check_pin(verify_in.pin_code, user.pin_code):
        logger.warning(f"Incorrect PIN attempt for user ID {user_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect PIN.",
        )

    logger.info(f"PIN verified successfully for user ID {user_id}")
    return {"message": "PIN verified successfully."}
