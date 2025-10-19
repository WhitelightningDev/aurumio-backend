from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class BankDetailCreate(BaseModel):
    bank_name: str
    account_name: str
    account_number: str
    branch_code: str


class BankDetailUpdate(BaseModel):
    bank_name: str | None = None
    account_name: str | None = None
    account_number: str | None = None
    branch_code: str | None = None


class BankDetailPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    bank_name: str
    account_name: str
    account_number: str
    branch_code: str


class AdminBankCreate(BaseModel):
    bank_name: str
    account_name: str
    account_number: str
    branch_code: str
    reference_hint: str
    is_active: bool = True


class AdminBankUpdate(BaseModel):
    bank_name: str | None = None
    account_name: str | None = None
    account_number: str | None = None
    branch_code: str | None = None
    reference_hint: str | None = None
    is_active: bool | None = None


class AdminBankPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bank_name: str
    account_name: str
    account_number: str
    branch_code: str
    reference_hint: str
    is_active: bool

