from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    account_name: str
    email: EmailStr
    cell_number: str
    notify_whatsapp: bool
    notify_sms: bool
    notify_email: bool
    is_superuser: bool
    kyc_verified: bool


class UserUpdate(BaseModel):
    account_name: str | None = None
    cell_number: str | None = None
    notify_whatsapp: bool | None = None
    notify_sms: bool | None = None
    notify_email: bool | None = None
