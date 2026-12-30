from datetime import datetime, time, timedelta

from app.models.chore import ChoreLog
from app.services.chores import today


def complete(client, chore, user):
    return client.post(f"/chores/{chore['id']}/complete", json={"user_id": user["id"]})


def balance(client, user):
    return next(u for u in client.get("/users/").json() if u["id"] == user["id"])["points_balance"]


def log_days_ago(db, chore, user, days_ago):
    """Backdate a completion (noon UTC, so its Eastern date is the intended day)."""
    db.add(ChoreLog(
        chore_id=chore["id"], user_id=user["id"], points_awarded=10, streak_count=1,
        completed_at=datetime.combine(today() - timedelta(days=days_ago), time(12)),
    ))
    db.commit()


def test_completing_awards_points_and_hides_a_daily_chore(client, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore()
    assert complete(client, chore, sam).status_code == 201
    assert balance(client, sam) == 10
    assert client.get("/chores/").json() == []


def test_a_chore_cannot_be_completed_twice_in_a_day(client, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore()
    assert complete(client, chore, sam).status_code == 201
    assert complete(client, chore, sam).status_code == 409
    assert balance(client, sam) == 10


def test_the_server_ignores_points_and_streaks_sent_by_the_browser(client, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore()
    r = client.post(f"/chores/{chore['id']}/complete",
                    json={"user_id": sam["id"], "points_awarded": 9999, "streak_count": 99})
    assert (r.json()["points_awarded"], r.json()["streak_count"]) == (10, 1)


def test_third_day_in_a_row_earns_the_bonus(client, db, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore()
    log_days_ago(db, chore, sam, 1)
    log_days_ago(db, chore, sam, 2)

    listed = client.get(f"/chores/?user_id={sam['id']}").json()[0]
    assert (listed["streak_count"], listed["next_points"]) == (2, 12)

    done = complete(client, chore, sam).json()
    assert (done["streak_count"], done["points_awarded"]) == (3, 12)


def test_streaks_belong_to_one_person(client, db, make_user, make_chore):
    sam, alex, chore = make_user("Sam"), make_user("Alex"), make_chore()
    log_days_ago(db, chore, sam, 1)
    log_days_ago(db, chore, sam, 2)
    done = complete(client, chore, alex).json()
    assert (done["streak_count"], done["points_awarded"]) == (1, 10)


def test_repeatable_chore_stays_listed_until_each_persons_daily_limit(client, make_user, make_chore):
    sam, alex = make_user("Sam"), make_user("Alex")
    chore = make_chore(frequency="repeatable", daily_limit=2)
    assert [complete(client, chore, sam).status_code for _ in range(3)] == [201, 201, 409]

    seen = client.get(f"/chores/?user_id={sam['id']}").json()[0]
    assert (seen["completions_today"], seen["can_complete"]) == (2, False)
    assert complete(client, chore, alex).status_code == 201  # limits are per person


def listed(client, **params):
    return client.get("/chores/", params=params).json()


def test_archiving_hides_a_chore_and_restoring_brings_it_back(client, make_chore):
    chore = make_chore(title="Dishes")
    assert client.post(f"/chores/{chore['id']}/archive").status_code == 200
    assert listed(client) == []
    assert [c["title"] for c in listed(client, archived="true")] == ["Dishes"]

    assert client.post(f"/chores/{chore['id']}/restore").status_code == 200
    assert [c["title"] for c in listed(client)] == ["Dishes"]
    assert listed(client, archived="true") == []


def test_an_archived_chore_cannot_be_completed(client, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore()
    client.post(f"/chores/{chore['id']}/archive")
    assert complete(client, chore, sam).status_code == 409


def test_a_chore_with_history_cannot_be_deleted_but_can_be_archived(client, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore()
    complete(client, chore, sam)
    assert client.delete(f"/chores/{chore['id']}").status_code == 409
    assert client.get(f"/chores/{chore['id']}").status_code == 200  # still there
    assert client.post(f"/chores/{chore['id']}/archive").status_code == 200


def test_a_chore_nobody_has_done_can_be_deleted(client, make_chore):
    chore = make_chore()
    assert client.delete(f"/chores/{chore['id']}").status_code == 204
    assert client.get(f"/chores/{chore['id']}").status_code == 404


def test_editing_a_chore_keeps_its_history(client, db, make_user, make_chore):
    sam, chore = make_user("Sam"), make_chore(title="Dishes", point_value=10)
    complete(client, chore, sam)
    body = {"title": "Dishes and pans", "chore_type": "pool", "frequency": "daily", "point_value": 20}
    r = client.put(f"/chores/{chore['id']}", json=body)
    assert (r.json()["title"], r.json()["point_value"]) == ("Dishes and pans", 20)
    assert db.query(ChoreLog).filter_by(chore_id=chore["id"]).count() == 1


def test_switching_a_chore_to_the_pool_clears_its_assignee(client, make_user, make_chore):
    sam = make_user("Sam")
    chore = make_chore(chore_type="assigned", assigned_user_id=sam["id"])
    body = {"title": "Dishes", "chore_type": "pool", "frequency": "daily", "point_value": 10, "assigned_user_id": sam["id"]}
    assert client.put(f"/chores/{chore['id']}", json=body).json()["assigned_user_id"] is None


def test_editing_with_an_unknown_assignee_is_a_404(client, make_chore):
    chore = make_chore()
    body = {"title": "Dishes", "chore_type": "assigned", "frequency": "daily", "point_value": 10, "assigned_user_id": 999}
    assert client.put(f"/chores/{chore['id']}", json=body).status_code == 404
