from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PaymentMarkRequest(BaseModel):
    amount: float
    reference: str
    proof_file_id: str | None = None
    model_config = ConfigDict(json_schema_extra={
        "example": {"amount": 100000.0, "reference": "REF123"}
    })


class ShipmentMarkRequest(BaseModel):
    method: str
    tracking_number: str
    waybill_file_id: str | None = None


class PendingTxPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    buyer_offer_id: str | None
    seller_offer_id: str | None
    product_id: str
    qty: int
    price_per_unit_gross: float
    buyer_net_to_seller_per_unit: float
    state: str
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "id": "<uuid>",
            "qty": 2,
            "price_per_unit_gross": 50000,
            "buyer_net_to_seller_per_unit": 50000,
            "state": "MATCHED"
        }
    })
