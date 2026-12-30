START = "2026-11-07"  # a Saturday


def set_up_rotation(client, make_user):
    ann, ben, cy = make_user("Ann"), make_user("Ben"), make_user("Cy")
    r = client.post("/dinner/rotation", json={"starts_on": START, "user_order": [ann["id"], ben["id"], cy["id"]]})
    assert r.status_code == 201
    return ann, ben, cy


def picks(client):
    rows = client.get("/dinner/?start=2026-11-07&end=2026-12-05").json()
    return [(row["day"], row["user_id"]) for row in rows]


def test_rotation_cycles_through_everyone(client, make_user):
    ann, ben, cy = set_up_rotation(client, make_user)
    assert [uid for _, uid in picks(client)] == [ann["id"], ben["id"], cy["id"], ann["id"], ben["id"]]


def test_a_cover_moves_the_skipped_turn_to_the_next_saturday(client, make_user):
    ann, ben, cy = set_up_rotation(client, make_user)
    assert client.put("/dinner/2026-11-14", json={"user_id": ann["id"]}).status_code == 200  # Ben can't go
    assert picks(client) == [
        ("2026-11-07", ann["id"]), ("2026-11-14", ann["id"]), ("2026-11-21", ben["id"]),
        ("2026-11-28", cy["id"]), ("2026-12-05", ann["id"]),
    ]


def test_choosing_the_scheduled_person_puts_the_week_back(client, make_user):
    ann, ben, cy = set_up_rotation(client, make_user)
    client.put("/dinner/2026-11-14", json={"user_id": ann["id"]})
    r = client.put("/dinner/2026-11-14", json={"user_id": ben["id"]})  # Ben is the scheduled pick
    assert r.json()["is_override"] is False
    assert [uid for _, uid in picks(client)] == [ann["id"], ben["id"], cy["id"], ann["id"], ben["id"]]


def test_bad_requests_are_rejected(client, make_user):
    ann, *_ = set_up_rotation(client, make_user)
    assert client.put("/dinner/2026-11-10", json={"user_id": ann["id"]}).status_code == 422  # a Tuesday
    assert client.put("/dinner/2026-11-14", json={"user_id": 9999}).status_code == 404       # no such user
    assert client.post("/dinner/rotation", json={"starts_on": "2026-11-10", "user_order": [ann["id"]]}).status_code == 422
