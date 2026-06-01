"""In-memory data store for the warehouse service.

Holds users, warehouses, items, reservations and shipment records. The store is
process global. Tests call reset_store() to get a clean seeded state.
"""

from __future__ import annotations

from typing import Dict, List, Optional


class User:
    def __init__(self, user_id: str, name: str, token: str, role: str, warehouse_id: str):
        self.id = user_id
        self.name = name
        self.token = token
        self.role = role  # "operator" or "manager"
        self.warehouse_id = warehouse_id


class Item:
    def __init__(
        self,
        item_id: str,
        warehouse_id: str,
        name: str,
        total_stock: int,
        supplier_code: str,
        internal_ref: str,
        unit_cost: float,
        margin_pct: int,
    ):
        self.id = item_id
        self.warehouse_id = warehouse_id
        self.name = name
        self.total_stock = total_stock
        self.reserved = 0
        self.available = total_stock
        # private commercial data, owned by the warehouse, grouped in nested blocks
        self.procurement = {"supplier_code": supplier_code, "internal_ref": internal_ref}
        self.pricing = {"unit_cost": unit_cost, "margin_pct": margin_pct}


class Reservation:
    def __init__(self, res_id: str, item_id: str, user_id: str, qty: int):
        self.id = res_id
        self.item_id = item_id
        self.user_id = user_id
        self.qty = qty
        self.status = "active"  # "active" or "cancelled"


# module level tables
users: Dict[str, User] = {}
items: Dict[str, Item] = {}
reservations: Dict[str, Reservation] = {}
shipments: List[str] = []

_res_counter = {"n": 0}


def next_reservation_id() -> str:
    _res_counter["n"] += 1
    return f"res-{_res_counter['n']:04d}"


def user_by_token(token: Optional[str]) -> Optional[User]:
    if not token:
        return None
    for u in users.values():
        if u.token == token:
            return u
    return None


def reset_store() -> None:
    """Wipe and re-seed deterministic demo data."""
    users.clear()
    items.clear()
    reservations.clear()
    shipments.clear()
    _res_counter["n"] = 0

    users["u-risheel"] = User("u-risheel", "Risheel", "tok-risheel", "operator", "wh-a")
    users["u-vaibhav"] = User("u-vaibhav", "Vaibhav", "tok-vaibhav", "operator", "wh-a")
    users["u-priya"] = User("u-priya", "Priya", "tok-priya", "manager", "wh-a")
    users["u-manthan"] = User("u-manthan", "Manthan", "tok-manthan", "operator", "wh-b")

    # warehouse A items
    items["item-a-1"] = Item("item-a-1", "wh-a", "Steel Bracket", 100, "SUP-ALPHA-7731", "INTREF-ALPHA-3391", 12.50, 40)
    items["item-a-2"] = Item("item-a-2", "wh-a", "Copper Coil", 40, "SUP-ALPHA-5520", "INTREF-ALPHA-8852", 31.00, 35)
    # warehouse B item
    items["item-b-1"] = Item("item-b-1", "wh-b", "Rubber Gasket", 50, "SUP-BETA-9920", "INTREF-BETA-7742", 4.25, 55)
