from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class AddressCreate(BaseModel):
    label: str
    street: str
    city: str
    province: str
    postal_code: str
    pudo_locker_code: str | None = None
    is_default: bool = False


class AddressUpdate(BaseModel):
    label: str | None = None
    street: str | None = None
    city: str | None = None
    province: str | None = None
    postal_code: str | None = None
    pudo_locker_code: str | None = None
    is_default: bool | None = None


class AddressPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    label: str
    street: str
    city: str
    province: str
    postal_code: str
    country: str
    pudo_locker_code: str | None
    is_default: bool

