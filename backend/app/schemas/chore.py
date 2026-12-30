from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ChoreBase(BaseModel):
    title: str
    description: Optional[str] = None
    chore_type: str = "pool"  # "assigned" or "pool"
    frequency: str = "one-off"  # "one-off", "daily", "weekly", "monthly", "repeatable"
    point_value: int = 100
    assigned_user_id: Optional[int] = None
    daily_limit: Optional[int] = Field(default=None, ge=1)  # repeatable only; None = unlimited


class ChoreCreate(ChoreBase):
    pass


class UserBasicResponse(BaseModel):
    id: int
    name: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class ChoreResponse(ChoreBase):
    id: int
    last_completed_at: Optional[datetime] = None
    assigned_user: Optional[UserBasicResponse] = None
    # Filled in by GET /chores/?user_id=... for that one person
    streak_count: int = 0
    completions_today: int = 0
    next_points: Optional[int] = None  # what completing now would earn, bonus included
    can_complete: bool = True
    is_archived: bool = False

    model_config = ConfigDict(from_attributes=True)


class ChoreUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    chore_type: Optional[str] = None
    frequency: Optional[str] = None
    point_value: Optional[int] = None
    assigned_user_id: Optional[int] = None
    daily_limit: Optional[int] = None


class ChoreComplete(BaseModel):
    user_id: int


class ChoreLogResponse(BaseModel):
    id: int
    chore_id: int
    user_id: int
    completed_at: datetime
    points_awarded: int
    streak_count: int

    model_config = ConfigDict(from_attributes=True)
