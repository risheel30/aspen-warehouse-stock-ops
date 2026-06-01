"""Request body schemas."""

from __future__ import annotations

from pydantic import BaseModel


class ReserveBody(BaseModel):
    qty: int


class RestockBody(BaseModel):
    shipment_id: str
    qty: int


class AdjustBody(BaseModel):
    delta: int
    reason: str
