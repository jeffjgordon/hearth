def event_body(calendar_ids, **extra):
    return {"title": "Dentist", "start_time": "2026-11-12T15:00:00", "end_time": "2026-11-12T16:00:00",
            "calendar_ids": calendar_ids, **extra}


def make_event(client, calendar_ids, **extra):
    r = client.post("/events/", json=event_body(calendar_ids, **extra))
    assert r.status_code == 200, r.text
    return r.json()


def person_calendar(client, user):
    return next(c for c in client.get("/calendars/").json() if c["user_id"] == user["id"])


def test_an_event_can_belong_to_several_calendars(client, family, make_user):
    sam, dad = make_user("Sam"), make_user("Dad")
    scouts = client.post("/calendars/", json={"name": "Scouts", "color": "#a855f7"}).json()
    ids = [person_calendar(client, sam)["id"], person_calendar(client, dad)["id"], scouts["id"]]

    event = make_event(client, ids, title="Campout")
    assert event["calendar_ids"] == sorted(ids)
    assert event["color"] == "#a855f7"  # the category's color wins
    assert client.get("/events/").json()[0]["calendar_ids"] == sorted(ids)


def test_without_a_category_the_event_uses_the_first_persons_color(client, family, make_user):
    sam, dad = make_user("Sam"), make_user("Dad")
    sam_cal, dad_cal = person_calendar(client, sam), person_calendar(client, dad)
    event = make_event(client, [family.id, dad_cal["id"], sam_cal["id"]])
    assert event["color"] == sam_cal["color"]  # Sam was added first


def test_events_need_real_calendars(client, family):
    assert client.post("/events/", json=event_body([])).status_code == 422
    assert client.post("/events/", json=event_body([999])).status_code == 404


def test_editing_and_deleting_an_event(client, family, make_user):
    sam_cal = person_calendar(client, make_user("Sam"))
    event = make_event(client, [family.id])

    r = client.put(f"/events/{event['id']}", json=event_body([sam_cal["id"]], title="Dentist 2"))
    assert (r.json()["title"], r.json()["calendar_ids"]) == ("Dentist 2", [sam_cal["id"]])

    assert client.delete(f"/events/{event['id']}").status_code == 204
    assert client.get("/events/").json() == []
    assert client.delete(f"/events/{event['id']}").status_code == 404
