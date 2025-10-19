from __future__ import annotations

from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class MarketPricePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: str
    price_zar: float
    source: str


class ActiveOrderRow(BaseModel):
    product_id: str
    side: str
    qty_remaining: int
    price_per_unit_gross: float
    total_value: float
    status: str

