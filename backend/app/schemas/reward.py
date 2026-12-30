from datetime import datetime
from typing import Annotated, Optional
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class RewardBase(BaseModel):
    title: str
    description: Optional[str] = None
    point_cost: int


class RewardCreate(RewardBase):
    title: Title
    point_cost: int = Field(gt=0)


class RewardResponse(RewardBase):
    id: int
    is_archived: bool = False

    model_config = ConfigDict(from_attributes=True)


class RewardRedemptionCreate(BaseModel):
    reward_id: int
    user_id: int


class RewardRedemptionUpdate(BaseModel):
    status: str  # 'approved' or 'denied'
    reviewer_user_id: int  # Required to verify adult/parent permissions


class RewardRedemptionResponse(BaseModel):
    id: int
    reward_id: int
    user_id: int
    status: str
    requested_at: datetime
    resolved_at: Optional[datetime] = None
    reward: Optional[RewardResponse] = None

    model_config = ConfigDict(from_attributes=True)
