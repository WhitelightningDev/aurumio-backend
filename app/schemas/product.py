from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ProductPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    code: str
    unit: str
    is_active: bool

