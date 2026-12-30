from datetime import datetime
from typing import Annotated, Literal, Optional
from pydantic import BaseModel, ConfigDict, StringConstraints

Role = Literal["adult", "child"]
Pin = Annotated[str, StringConstraints(pattern=r"^\d{4,6}$")]  # 4 to 6 digits


class UserBase(BaseModel):
    username: str
    name: str
    role: str = "child"  # plain str here so existing rows always load
    points_balance: int = 0
    cash_earned: float = 0.0


class UserCreate(UserBase):
    role: Role = "child"
    pin_code: Optional[Pin] = None


class UserUpdate(BaseModel):
    username: Optional[str] = None
    name: Optional[str] = None
    role: Optional[Role] = None
    points_balance: Optional[int] = None
    cash_earned: Optional[float] = None
    pin_code: Optional[Pin] = None


class UserPinVerify(BaseModel):
    pin_code: str


class UserResponse(UserBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
