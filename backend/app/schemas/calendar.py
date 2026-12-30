from typing import Annotated, List, Optional
from pydantic import BaseModel, BeforeValidator, StringConstraints


def _https(value):
    """Calendar apps often hand out webcal:// links; underneath they are https://."""
    if isinstance(value, str):
        value = value.strip()
        if value.lower().startswith("webcal://"):
            value = "https://" + value[len("webcal://"):]
    return value


CalendarName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
FeedUrl = Annotated[str, BeforeValidator(_https), StringConstraints(max_length=2048, pattern=r"^https://\S+$")]


class CalendarCreate(BaseModel):
    name: CalendarName
    color: Color
    feed_url: Optional[FeedUrl] = None  # given: connect an outside calendar; missing: a plain category


class CalendarUpdate(BaseModel):
    name: Optional[CalendarName] = None
    color: Optional[Color] = None
    is_archived: Optional[bool] = None
    feed_url: Optional[FeedUrl] = None


class CalendarResponse(BaseModel):
    id: int
    name: str
    color: str
    kind: str
    user_id: Optional[int] = None
    is_archived: bool


class FeedEvent(BaseModel):
    id: str
    calendar_id: int
    title: str
    start: str
    end: Optional[str] = None
    all_day: bool
    location: Optional[str] = None
    description: Optional[str] = None
    color: str


class FeedProblem(BaseModel):
    calendar_id: int
    message: str


class FeedEventsResponse(BaseModel):
    events: List[FeedEvent]
    errors: List[FeedProblem]
