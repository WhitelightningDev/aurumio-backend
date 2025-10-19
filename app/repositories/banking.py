from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.banking import AdminBankAccount, UserBankDetail


class AdminBankRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, obj: AdminBankAccount) -> AdminBankAccount:
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def list_all(self) -> list[AdminBankAccount]:
        res = await self.session.execute(select(AdminBankAccount).order_by(AdminBankAccount.created_at.desc()))
        return list(res.scalars().all())

    async def get(self, bank_id: str) -> Optional[AdminBankAccount]:
        return await self.session.get(AdminBankAccount, bank_id)


class UserBankRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_for_user(self, user_id: str) -> Optional[UserBankDetail]:
        res = await self.session.execute(select(UserBankDetail).where(UserBankDetail.user_id == user_id).limit(1))
        return res.scalars().first()

    async def add(self, obj: UserBankDetail) -> UserBankDetail:
        self.session.add(obj)
        await self.session.flush()
        return obj

