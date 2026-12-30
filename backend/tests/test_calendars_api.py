def calendars(client, **params):
    return client.get("/calendars/", params=params).json()


def test_people_get_a_calendar_when_they_are_added(client, family, make_user):
    sam = make_user("Sam")
    whole, person = calendars(client)
    assert (whole["kind"], person["kind"]) == ("family", "person")
    assert (person["name"], person["user_id"]) == ("Sam", sam["id"])
    assert person["color"] != whole["color"]


def test_each_person_gets_a_different_color(client, family, make_user):
    for name in ("Sam", "Alex", "Mom"):
        make_user(name)
    colors = [c["color"] for c in calendars(client)]
    assert len(colors) == len(set(colors))


def test_categories_can_be_added_recolored_and_archived(client, family):
    r = client.post("/calendars/", json={"name": "  Scouts ", "color": "#a855f7"})
    assert r.status_code == 201
    scouts = r.json()
    assert (scouts["name"], scouts["kind"]) == ("Scouts", "category")

    assert client.patch(f"/calendars/{scouts['id']}", json={"color": "#112233"}).json()["color"] == "#112233"

    client.patch(f"/calendars/{scouts['id']}", json={"is_archived": True})
    assert "Scouts" not in [c["name"] for c in calendars(client)]
    assert "Scouts" in [c["name"] for c in calendars(client, include_archived="true")]


def test_bad_colors_and_names_are_rejected(client, family):
    assert client.post("/calendars/", json={"name": "X", "color": "red"}).status_code == 422
    assert client.post("/calendars/", json={"name": "   ", "color": "#aabbcc"}).status_code == 422


def test_automatic_calendars_only_allow_a_color_change(client, family, make_user):
    make_user("Sam")
    whole, person = calendars(client)
    assert client.patch(f"/calendars/{whole['id']}", json={"color": "#010203"}).status_code == 200
    assert client.patch(f"/calendars/{person['id']}", json={"is_archived": True}).status_code == 409
    assert client.patch(f"/calendars/{person['id']}", json={"name": "Other"}).status_code == 409
    assert client.patch("/calendars/999", json={"color": "#010203"}).status_code == 404
