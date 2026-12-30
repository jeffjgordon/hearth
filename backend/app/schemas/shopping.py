from datetime import datetime
from typing import Annotated, List, Optional
from pydantic import BaseModel, ConfigDict, StringConstraints

ListName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
ItemName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ListCreate(BaseModel):
    name: ListName


class ItemCreate(BaseModel):
    name: ItemName
    added_by_user_id: Optional[int] = None


class ItemUpdate(BaseModel):
    name: Optional[ItemName] = None
    is_checked: Optional[bool] = None


class ItemResponse(BaseModel):
    id: int
    list_id: int
    name: str
    is_checked: bool
    added_by_user_id: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ListResponse(BaseModel):
    id: int
    name: str
    items: List[ItemResponse] = []

    model_config = ConfigDict(from_attributes=True)
