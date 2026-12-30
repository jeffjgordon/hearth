def make_reward(client, **overrides):
    body = {"title": "Movie night", "description": "Pick the movie", "point_cost": 50, **overrides}
    r = client.post("/rewards/", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def give_points(client, user, points):
    assert client.put(f"/users/{user['id']}", json={"points_balance": points}).status_code == 200


def balance(client, user):
    return next(u for u in client.get("/users/").json() if u["id"] == user["id"])["points_balance"]


def request_reward(client, reward, user):
    return client.post("/rewards/request", json={"reward_id": reward["id"], "user_id": user["id"]})


def review(client, request, reviewer, status):
    return client.patch(f"/rewards/requests/{request['id']}", json={"status": status, "reviewer_user_id": reviewer["id"]})


def adult(make_user):
    return make_user("Mom", role="adult", pin="1234")


def test_approving_a_request_deducts_the_points(client, make_user):
    sam, mom = make_user("Sam"), adult(make_user)
    give_points(client, sam, 100)
    request = request_reward(client, make_reward(client, point_cost=60), sam).json()
    assert review(client, request, mom, "approved").status_code == 200
    assert balance(client, sam) == 40


def test_a_request_can_only_be_decided_once(client, make_user):
    sam, mom = make_user("Sam"), adult(make_user)
    give_points(client, sam, 100)
    request = request_reward(client, make_reward(client, point_cost=60), sam).json()
    assert review(client, request, mom, "approved").status_code == 200
    assert review(client, request, mom, "approved").status_code == 409  # no second charge
    assert review(client, request, mom, "denied").status_code == 409
    assert balance(client, sam) == 40


def test_a_denial_costs_nothing(client, make_user):
    sam, mom = make_user("Sam"), adult(make_user)
    give_points(client, sam, 100)
    request = request_reward(client, make_reward(client, point_cost=60), sam).json()
    assert review(client, request, mom, "denied").status_code == 200
    assert balance(client, sam) == 100


def test_children_cannot_decide_requests(client, make_user):
    sam = make_user("Sam")
    give_points(client, sam, 100)
    request = request_reward(client, make_reward(client), sam).json()
    assert review(client, request, sam, "approved").status_code == 403


def test_requests_need_enough_points(client, make_user):
    sam = make_user("Sam")
    assert request_reward(client, make_reward(client, point_cost=50), sam).status_code == 400


def test_costs_and_titles_are_validated(client):
    assert client.post("/rewards/", json={"title": "Free points", "point_cost": -50}).status_code == 422
    assert client.post("/rewards/", json={"title": "Free", "point_cost": 0}).status_code == 422
    assert client.post("/rewards/", json={"title": "   ", "point_cost": 10}).status_code == 422


def test_archiving_hides_a_reward_and_blocks_new_requests(client, make_user):
    sam = make_user("Sam")
    give_points(client, sam, 100)
    reward = make_reward(client, title="Movie night")

    assert client.post(f"/rewards/{reward['id']}/archive").status_code == 200
    assert client.get("/rewards/").json() == []
    assert [r["title"] for r in client.get("/rewards/", params={"archived": "true"}).json()] == ["Movie night"]
    assert request_reward(client, reward, sam).status_code == 409

    assert client.post(f"/rewards/{reward['id']}/restore").status_code == 200
    assert request_reward(client, reward, sam).status_code == 201


def test_history_keeps_the_reward_after_it_is_archived(client, make_user):
    sam = make_user("Sam")
    give_points(client, sam, 100)
    reward = make_reward(client, title="Movie night")
    request_reward(client, reward, sam)
    client.post(f"/rewards/{reward['id']}/archive")
    assert client.get("/rewards/requests").json()[0]["reward"]["title"] == "Movie night"


def test_a_reward_with_history_cannot_be_deleted_but_one_without_can(client, make_user):
    sam = make_user("Sam")
    give_points(client, sam, 100)
    used, unused = make_reward(client, title="Used"), make_reward(client, title="Unused")
    request_reward(client, used, sam)

    assert client.delete(f"/rewards/{used['id']}").status_code == 409
    assert client.delete(f"/rewards/{unused['id']}").status_code == 204
    assert [r["title"] for r in client.get("/rewards/").json()] == ["Used"]


def test_a_cost_cannot_change_while_requests_are_pending(client, make_user):
    sam, mom = make_user("Sam"), adult(make_user)
    give_points(client, sam, 100)
    reward = make_reward(client, point_cost=50)
    request = request_reward(client, reward, sam).json()

    same_cost = {"title": "Movie night!", "description": None, "point_cost": 50}
    new_cost = {**same_cost, "point_cost": 80}
    assert client.put(f"/rewards/{reward['id']}", json=same_cost).status_code == 200  # wording can change
    assert client.put(f"/rewards/{reward['id']}", json=new_cost).status_code == 409

    review(client, request, mom, "denied")
    assert client.put(f"/rewards/{reward['id']}", json=new_cost).json()["point_cost"] == 80
