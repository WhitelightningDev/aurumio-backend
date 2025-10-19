from __future__ import annotations

from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.utils.money import q2, q3


class OfferCreate(BaseModel):
    side: str
    product_id: str
    price_per_unit_gross: Decimal
    qty_total: Decimal = Field(gt=0)

    @field_validator("price_per_unit_gross")
    @classmethod
    def _q2(cls, v: Decimal):
        return q2(v)

    @field_validator("qty_total")
    @classmethod
    def _q3(cls, v: Decimal):
        return q3(v)

    model_config = ConfigDict(json_schema_extra={
        "examples": [
            {
                "summary": "Create SELL R100",
                "value": {
                    "side": "SELL",
                    "product_id": "<uuid>",
                    "price_per_unit_gross": "100.00",
                    "qty_total": "1"
                }
            },
            {
                "summary": "Create BUY R100",
                "value": {
                    "side": "BUY",
                    "product_id": "<uuid>",
                    "price_per_unit_gross": "100.00",
                    "qty_total": "1"
                }
            }
        ]
    })


class OfferUpdate(BaseModel):
    price_per_unit_gross: Decimal | None = None
    qty_total: Decimal | None = None
    status: str | None = None


class OfferPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    side: str
    product_id: str
    price_per_unit_gross: Decimal
    seller_net_per_unit: Decimal
    buyer_net_to_seller_per_unit: Decimal
    qty_total: Decimal
    qty_remaining: Decimal
    status: str
