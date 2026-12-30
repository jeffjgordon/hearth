from app.models.shopping import ShoppingItem


def make_list(client, name="Costco"):
    r = client.post("/shopping/lists", json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()


def add_item(client, shopping_list, name="Milk", **extra):
    r = client.post(f"/shopping/lists/{shopping_list['id']}/items", json={"name": name, **extra})
    assert r.status_code == 201, r.text
    return r.json()


def all_lists(client):
    return client.get("/shopping/lists").json()


def test_lists_come_back_with_their_items(client, make_user):
    sam = make_user("Sam")
    costco, grocery = make_list(client, "Costco"), make_list(client, "Local Grocery")
    add_item(client, costco, "Paper towels", added_by_user_id=sam["id"])
    add_item(client, costco, "Eggs")

    lists = all_lists(client)
    assert [l["name"] for l in lists] == ["Costco", "Local Grocery"]
    assert [i["name"] for i in lists[0]["items"]] == ["Paper towels", "Eggs"]
    assert lists[0]["items"][0]["added_by_user_id"] == sam["id"]
    assert lists[1]["items"] == []


def test_checking_an_item_off_then_renaming_it(client):
    item = add_item(client, make_list(client), "Milk")
    r = client.patch(f"/shopping/items/{item['id']}", json={"is_checked": True})
    assert r.json()["is_checked"] is True
    r = client.patch(f"/shopping/items/{item['id']}", json={"name": "Oat milk"})
    assert (r.json()["name"], r.json()["is_checked"]) == ("Oat milk", True)  # rename keeps the checked state


def test_clearing_checked_items_leaves_the_rest(client):
    costco, grocery = make_list(client, "Costco"), make_list(client, "Local Grocery")
    milk, eggs, bread = (add_item(client, costco, n) for n in ("Milk", "Eggs", "Bread"))
    add_item(client, grocery, "Apples")
    for item in (milk, bread):
        client.patch(f"/shopping/items/{item['id']}", json={"is_checked": True})

    assert client.post(f"/shopping/lists/{costco['id']}/clear-checked").status_code == 204
    lists = all_lists(client)
    assert [i["name"] for i in lists[0]["items"]] == ["Eggs"]
    assert [i["name"] for i in lists[1]["items"]] == ["Apples"]  # other lists untouched


def test_deleting_a_list_deletes_its_items(client, db):
    costco = make_list(client)
    add_item(client, costco, "Milk")
    assert client.delete(f"/shopping/lists/{costco['id']}").status_code == 204
    assert all_lists(client) == []
    assert db.query(ShoppingItem).count() == 0


def test_deleting_one_item(client):
    costco = make_list(client)
    milk, eggs = add_item(client, costco, "Milk"), add_item(client, costco, "Eggs")
    assert client.delete(f"/shopping/items/{milk['id']}").status_code == 204
    assert [i["name"] for i in all_lists(client)[0]["items"]] == ["Eggs"]


def test_names_are_trimmed_and_blanks_rejected(client):
    assert make_list(client, "  Costco  ")["name"] == "Costco"
    assert client.post("/shopping/lists", json={"name": "   "}).status_code == 422
    costco = all_lists(client)[0]
    assert client.post(f"/shopping/lists/{costco['id']}/items", json={"name": ""}).status_code == 422


def test_unknown_lists_items_and_users_are_404(client):
    costco = make_list(client)
    assert client.post("/shopping/lists/999/items", json={"name": "Milk"}).status_code == 404
    assert client.post(f"/shopping/lists/{costco['id']}/items", json={"name": "Milk", "added_by_user_id": 999}).status_code == 404
    assert client.patch("/shopping/items/999", json={"is_checked": True}).status_code == 404
    assert client.put("/shopping/lists/999", json={"name": "X"}).status_code == 404
