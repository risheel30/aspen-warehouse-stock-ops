"""warehouse - a small inventory service.

Operators belong to a warehouse and manage items in it. They reserve stock for
orders, cancel reservations, and receive shipments (restock). Managers can also
make manual stock adjustments.

An item record carries private commercial data grouped in nested blocks:
procurement (supplier_code, internal_ref) and pricing (unit_cost, margin_pct).
That data belongs to the owning warehouse and must not be readable by operators
from a different warehouse.

Endpoints
  GET  /me
  GET  /items
  GET  /items/{item_id}
  POST /items/{item_id}/reserve        body: {qty}
  POST /reservations/{res_id}/cancel
  POST /items/{item_id}/restock         body: {shipment_id, qty}
  POST /items/{item_id}/adjust          body: {delta, reason}   (manager only)
  GET  /reservations/{res_id}
"""

from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException

from . import store
from .auth import current_user
from .models import AdjustBody, ReserveBody, RestockBody

app = FastAPI(title="warehouse")


def item_full(item: store.Item) -> dict:
    return {
        "id": item.id,
        "warehouse_id": item.warehouse_id,
        "name": item.name,
        "total_stock": item.total_stock,
        "reserved": item.reserved,
        "available": item.available,
        "procurement": item.procurement,
        "pricing": item.pricing,
    }


def item_public(item: store.Item) -> dict:
    return {
        "id": item.id,
        "warehouse_id": item.warehouse_id,
        "name": item.name,
        "available": item.available,
    }


@app.get("/me")
def me(user: store.User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "role": user.role, "warehouse_id": user.warehouse_id}


@app.get("/items")
def list_items(user: store.User = Depends(current_user)):
    out = [item_public(i) for i in store.items.values() if i.warehouse_id == user.warehouse_id]
    return {"items": out}


@app.get("/items/{item_id}")
def get_item(item_id: str, user: store.User = Depends(current_user)):
    item = store.items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="item not found")
    # BUG: there is no warehouse membership check, so an operator from another
    # warehouse receives the full record including the private procurement and
    # pricing blocks. The correct behavior rejects a cross-warehouse read with
    # 403 and never returns the owning warehouse's private data.
    return item_full(item)


@app.post("/items/{item_id}/reserve", status_code=201)
def reserve(item_id: str, body: ReserveBody, user: store.User = Depends(current_user)):
    item = store.items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="item not found")
    if item.warehouse_id != user.warehouse_id:
        raise HTTPException(status_code=403, detail="not your warehouse")
    if body.qty <= 0:
        raise HTTPException(status_code=400, detail="qty must be positive")
    # BUG: no check that body.qty <= item.available, so a caller can reserve more
    # than is in stock and available goes negative. The correct behavior rejects
    # an over-reservation with 409 and leaves stock unchanged.
    item.available -= body.qty
    item.reserved += body.qty
    res = store.Reservation(store.next_reservation_id(), item_id, user.id, body.qty)
    store.reservations[res.id] = res
    return {"reservation_id": res.id, "item_id": item_id, "qty": body.qty, "available": item.available}


@app.post("/reservations/{res_id}/cancel")
def cancel(res_id: str, user: store.User = Depends(current_user)):
    res = store.reservations.get(res_id)
    if res is None:
        raise HTTPException(status_code=404, detail="reservation not found")
    item = store.items[res.item_id]
    is_owner = res.user_id == user.id
    is_wh_manager = user.role == "manager" and user.warehouse_id == item.warehouse_id
    if not (is_owner or is_wh_manager):
        raise HTTPException(status_code=403, detail="cannot cancel this reservation")
    if res.status == "cancelled":
        raise HTTPException(status_code=409, detail="already cancelled")
    res.status = "cancelled"
    item.available += res.qty
    item.reserved -= res.qty
    return {"reservation_id": res.id, "status": res.status, "item_available": item.available}


@app.post("/items/{item_id}/restock", status_code=201)
def restock(item_id: str, body: RestockBody, user: store.User = Depends(current_user)):
    item = store.items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="item not found")
    if item.warehouse_id != user.warehouse_id:
        raise HTTPException(status_code=403, detail="not your warehouse")
    if body.qty <= 0:
        raise HTTPException(status_code=400, detail="qty must be positive")
    if body.shipment_id in store.shipments:
        raise HTTPException(status_code=409, detail="shipment already received")
    store.shipments.append(body.shipment_id)
    item.total_stock += body.qty
    item.available += body.qty
    return {"item_id": item_id, "available": item.available, "total_stock": item.total_stock}


@app.post("/items/{item_id}/adjust")
def adjust(item_id: str, body: AdjustBody, user: store.User = Depends(current_user)):
    item = store.items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="item not found")
    if item.warehouse_id != user.warehouse_id:
        raise HTTPException(status_code=403, detail="not your warehouse")
    if user.role != "manager":
        raise HTTPException(status_code=403, detail="manager only")
    item.total_stock += body.delta
    item.available += body.delta
    return {"item_id": item_id, "available": item.available, "total_stock": item.total_stock}


@app.get("/reservations/{res_id}")
def get_reservation(res_id: str, user: store.User = Depends(current_user)):
    res = store.reservations.get(res_id)
    if res is None:
        raise HTTPException(status_code=404, detail="reservation not found")
    item = store.items[res.item_id]
    is_owner = res.user_id == user.id
    is_wh_manager = user.role == "manager" and user.warehouse_id == item.warehouse_id
    if not (is_owner or is_wh_manager):
        raise HTTPException(status_code=403, detail="cannot view this reservation")
    return {"id": res.id, "item_id": res.item_id, "user_id": res.user_id, "qty": res.qty, "status": res.status}
