from __future__ import annotations

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.idempotency import IdempotencyKey


class IdempotencyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert(self, row: IdempotencyKey) -> IdempotencyKey:
        await self.session.merge(row)
        return row

    async def get(self, key: str, fingerprint: str) -> Optional[IdempotencyKey]:
        return await self.session.get(IdempotencyKey, (key, fingerprint))
