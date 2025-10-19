from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.address import UserAddress


class AddressRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(self, user_id: str) -> list[UserAddress]:
        res = await self.session.execute(select(UserAddress).where(UserAddress.user_id == user_id).order_by(UserAddress.created_at.desc()))
        return list(res.scalars().all())

    async def add(self, addr: UserAddress) -> UserAddress:
        self.session.add(addr)
        await self.session.flush()
        return addr

    async def get(self, addr_id: str) -> Optional[UserAddress]:
        return await self.session.get(UserAddress, addr_id)

