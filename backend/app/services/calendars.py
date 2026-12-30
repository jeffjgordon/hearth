"""Calendar rules: colors and which color an event shows."""
from app.models.calendar import Calendar

FAMILY_COLOR = "#f59e0b"
NO_CALENDAR_COLOR = "#64748b"
# Violet is left out on purpose: it is reserved for Saturday dinners
PALETTE = ["#3b82f6", "#10b981", "#ef4444", "#ec4899", "#14b8a6", "#f97316", "#84cc16", "#06b6d4"]
KIND_PRIORITY = {"category": 0, "person": 1, "family": 2}


def next_color(used: list[str]) -> str:
    """The first palette color nobody has yet; when all are taken, start reusing them."""
    taken = {color.lower() for color in used}
    for color in PALETTE:
        if color not in taken:
            return color
    return PALETTE[len(used) % len(PALETTE)]


def new_person_calendar(user, used_colors: list[str]) -> Calendar:
    return Calendar(kind="person", user=user, color=next_color(used_colors))


def event_color(calendars) -> str:
    """An event takes its category's color, else its first person's, else the family color."""
    if not calendars:
        return NO_CALENDAR_COLOR
    return min(calendars, key=lambda c: (KIND_PRIORITY.get(c.kind, 99), c.id)).color
