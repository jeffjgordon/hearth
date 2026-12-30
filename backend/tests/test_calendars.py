from types import SimpleNamespace

from app.services.calendars import NO_CALENDAR_COLOR, PALETTE, event_color, next_color


def cal(kind, id, color):
    return SimpleNamespace(kind=kind, id=id, color=color)


def test_next_color_skips_taken_colors():
    assert next_color([]) == PALETTE[0]
    assert next_color([PALETTE[0], "#f59e0b"]) == PALETTE[1]
    assert next_color([c.upper() for c in PALETTE[:2]]) == PALETTE[2]


def test_next_color_reuses_the_palette_when_everything_is_taken():
    assert next_color(PALETTE + ["#000000"]) in PALETTE


def test_an_event_takes_its_category_then_a_person_then_the_family_color():
    family, sam, dad, scouts = cal("family", 1, "#fam"), cal("person", 5, "#sam"), cal("person", 3, "#dad"), cal("category", 9, "#scouts")
    assert event_color([family, sam, dad, scouts]) == "#scouts"
    assert event_color([family, sam, dad]) == "#dad"  # the earliest person
    assert event_color([family]) == "#fam"


def test_an_event_with_no_calendars_gets_a_neutral_color():
    assert event_color([]) == NO_CALENDAR_COLOR
