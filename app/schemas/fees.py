from __future__ import annotations

import datetime as dt
from pydantic import BaseModel, ConfigDict


class FeeScheduleCreate(BaseModel):
    product_id: str
    buyer_fixed: float = 0
    buyer_percent: float = 0
    seller_fixed: float = 0
    seller_percent: float = 0
    active_from: dt.datetime


class FeeScheduleUpdate(BaseModel):
    buyer_fixed: float | None = None
    buyer_percent: float | None = None
    seller_fixed: float | None = None
    seller_percent: float | None = None
    active_from: dt.datetime | None = None


class FeeSchedulePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    product_id: str
    buyer_fixed: float
    buyer_percent: float
    seller_fixed: float
    seller_percent: float
    active_from: dt.datetime

