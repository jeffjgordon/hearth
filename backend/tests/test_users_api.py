from app.models.user import User

NEW_USER = {"username": "sam", "name": "Sam", "role": "child",
            "points_balance": 0, "cash_earned": 0.0, "pin_code": None}


def verify(client, user, pin):
    return client.post(f"/users/{user['id']}/verify-pin", json={"pin_code": pin})


def test_pins_are_stored_hashed_and_verify_correctly(client, db, make_user):
    mom = make_user("Mom", role="adult", pin="1234")
    assert db.get(User, mom["id"]).pin_code != "1234"
    assert verify(client, mom, "1234").status_code == 200
    assert verify(client, mom, "9999").status_code == 401


def test_changing_a_pin_replaces_the_old_one(client, make_user):
    mom = make_user("Mom", role="adult", pin="1234")
    assert client.put(f"/users/{mom['id']}", json={"pin_code": "5678"}).status_code == 200
    assert verify(client, mom, "1234").status_code == 401
    assert verify(client, mom, "5678").status_code == 200


def test_the_api_never_returns_a_pin(client, make_user):
    mom = make_user("Mom", role="adult", pin="1234")
    assert "pin_code" not in mom
    assert all("pin_code" not in u for u in client.get("/users/").json())


def test_adult_profiles_need_a_pin(client):
    body = {**NEW_USER, "username": "mom", "name": "Mom", "role": "adult"}
    assert client.post("/users/", json=body).status_code == 422


def test_a_taken_username_is_a_409_not_a_500(client):
    assert client.post("/users/", json=NEW_USER).status_code == 201
    assert client.post("/users/", json=NEW_USER).status_code == 409


def test_roles_and_pins_are_validated(client):
    assert client.post("/users/", json={**NEW_USER, "role": "Adult"}).status_code == 422
    adult = {**NEW_USER, "username": "mom", "name": "Mom", "role": "adult"}
    assert client.post("/users/", json={**adult, "pin_code": "12"}).status_code == 422
    assert client.post("/users/", json={**adult, "pin_code": "abcd"}).status_code == 422


def test_changing_a_username_to_a_taken_one_is_a_409(client, make_user):
    make_user("Sam")
    alex = make_user("Alex")
    assert client.put(f"/users/{alex['id']}", json={"username": "sam"}).status_code == 409


def test_a_pin_cannot_be_cleared(client, make_user):
    mom = make_user("Mom", role="adult", pin="1234")
    client.put(f"/users/{mom['id']}", json={"pin_code": None})
    assert verify(client, mom, "1234").status_code == 200
