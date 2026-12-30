"""Chore rules: what counts as today, streaks, the streak bonus. Pure functions, no DB."""
from datetime import date, datetime, timedelta, timezone
from typing import Iterable
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/New_York")
STREAK_BONUS_AFTER = 3     # consecutive days (daily) or weeks (weekly) before the bonus applies
STREAK_BONUS_PERCENT = 15
WEEK_STARTS_ON = 0         # 0 = Monday ... 6 = Sunday

PERIOD_DAYS = {"daily": 1, "weekly": 7}  # the frequencies that build streaks


def local_day(moment: datetime) -> date:
    """Calendar day in the family's timezone. Naive datetimes are treated as UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(TZ).date()


def today() -> date:
    return datetime.now(TZ).date()


def period_start(frequency: str, day: date) -> date:
    """First day of the day or week that `day` falls in."""
    if frequency == "weekly":
        return day - timedelta(days=(day.weekday() - WEEK_STARTS_ON) % 7)
    return day


def is_done(frequency: str, last_completed_at: datetime | None, today_: date) -> bool:
    """True if the chore is already done for its current period (so it's hidden)."""
    if last_completed_at is None:
        return False
    if frequency == "one-off":
        return True
    if frequency in PERIOD_DAYS:
        return period_start(frequency, local_day(last_completed_at)) == period_start(frequency, today_)
    return False  # repeatable chores are never "done"


def completions_on(moments: Iterable[datetime], day: date) -> int:
    return sum(1 for m in moments if local_day(m) == day)


def at_daily_limit(chore, done_today: int) -> bool:
    return chore.frequency == "repeatable" and chore.daily_limit is not None and done_today >= chore.daily_limit


def _step(frequency: str) -> timedelta:
    return timedelta(days=PERIOD_DAYS[frequency])


def _periods(frequency: str, moments: Iterable[datetime]) -> set[date]:
    return {period_start(frequency, local_day(m)) for m in moments}


def _run(periods: set[date], start: date, step: timedelta) -> int:
    """How many consecutive periods, counting back from `start`, are in `periods`."""
    count = 0
    while start in periods:
        count += 1
        start -= step
    return count


def current_streak(frequency: str, moments: Iterable[datetime], today_: date) -> int:
    """The streak to display. Still alive if the last period was done but this one isn't yet."""
    if frequency not in PERIOD_DAYS:
        return 0
    periods = _periods(frequency, moments)
    here = period_start(frequency, today_)
    return _run(periods, here if here in periods else here - _step(frequency), _step(frequency))


def streak_if_completed(frequency: str, moments: Iterable[datetime], today_: date) -> int:
    """The streak this completion would have."""
    if frequency not in PERIOD_DAYS:
        return 1
    here = period_start(frequency, today_)
    return _run(_periods(frequency, moments) | {here}, here, _step(frequency))


def bonus_points(base: int, streak: int) -> int:
    if streak < STREAK_BONUS_AFTER:
        return 0
    return (base * STREAK_BONUS_PERCENT + 99) // 100  # rounds up


def points_for(base: int, streak: int) -> int:
    return base + bonus_points(base, streak)
