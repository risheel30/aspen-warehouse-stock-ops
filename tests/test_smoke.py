"""Smoke tests for the legitimate warehouse flow.

These walk the normal operator path so a reader can see how the api is meant to
be used. They assert only the happy path and stay green on the starter code.
"""


def test_me(client, auth_risheel):
    r = client.get("/me", headers=auth_risheel)
    assert r.status_code == 200
    assert r.json()["warehouse_id"] == "wh-a"


def test_list_items_is_scoped_to_warehouse(client, auth_risheel):
    r = client.get("/items", headers=auth_risheel)
    assert r.status_code == 200
    ids = {i["id"] for i in r.json()["items"]}
    assert "item-a-1" in ids
    assert "item-b-1" not in ids


def test_get_own_item(client, auth_risheel):
    r = client.get("/items/item-a-1", headers=auth_risheel)
    assert r.status_code == 200
    body = r.json()
    assert body["available"] == 100
    # an operator of the owning warehouse sees the private commercial blocks
    assert body["procurement"]["supplier_code"] == "SUP-ALPHA-7731"
    assert body["pricing"]["unit_cost"] == 12.50


def test_reserve_within_stock(client, auth_risheel):
    r = client.post("/items/item-a-1/reserve", headers=auth_risheel, json={"qty": 10})
    assert r.status_code == 201
    body = r.json()
    assert body["available"] == 90
    assert body["reservation_id"].startswith("res-")


def test_cancel_reservation_returns_ok(client, auth_risheel):
    res = client.post("/items/item-a-1/reserve", headers=auth_risheel, json={"qty": 10})
    rid = res.json()["reservation_id"]
    r = client.post(f"/reservations/{rid}/cancel", headers=auth_risheel)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"


def test_restock_adds_stock(client, auth_risheel):
    r = client.post(
        "/items/item-a-1/restock",
        headers=auth_risheel,
        json={"shipment_id": "ship-001", "qty": 25},
    )
    assert r.status_code == 201
    assert r.json()["available"] == 125


def test_manager_adjust(client, auth_priya):
    r = client.post(
        "/items/item-a-1/adjust",
        headers=auth_priya,
        json={"delta": -5, "reason": "damaged"},
    )
    assert r.status_code == 200
    assert r.json()["available"] == 95
