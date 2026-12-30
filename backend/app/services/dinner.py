"""Who picks Saturday dinner. Pure functions: no DB, easy to test."""
from datetime import date, timedelta

SATURDAY = 5  # date.weekday()


def saturdays(start: date, end: date):
    day = start + timedelta(days=(SATURDAY - start.weekday()) % 7)
    while day <= end:
        yield day
        day += timedelta(weeks=1)


def pick_for(day: date, rotations, overrides: dict[date, int]):
    """Return (user_id, is_override) for a Saturday, or None if no rotation applies.

    rotations: objects with .starts_on and .user_order, sorted by starts_on.
    overrides: {saturday: covering_user_id}. A covered Saturday doesn't use up
    a turn, so the person it skipped goes next and everyone after shifts a week.
    """
    rotation = next((r for r in reversed(rotations) if r.starts_on <= day), None)
    if rotation is None or not rotation.user_order:
        return None
    if day in overrides:
        return overrides[day], True
    weeks = (day - rotation.starts_on).days // 7
    covered = sum(1 for d in overrides if rotation.starts_on <= d < day)
    return rotation.user_order[(weeks - covered) % len(rotation.user_order)], False


def scheduled_for(day: date, rotations, overrides: dict[date, int]):
    """Who the rotation says picks on `day`, ignoring any override on that day."""
    return pick_for(day, rotations, {d: u for d, u in overrides.items() if d != day})
