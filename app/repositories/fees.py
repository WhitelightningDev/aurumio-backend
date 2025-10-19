from __future__ import annotations

import datetime as dt
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pricing import FeeSchedule


class FeeScheduleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, fs: FeeSchedule) -> FeeSchedule:
        self.session.add(fs)
        await self.session.flush()
        return fs

    async def get_active_for_product(self, product_id: str, at: Optional[dt.datetime] = None) -> Optional[FeeSchedule]:
        at = at or dt.datetime.utcnow()
        res = await self.session.execute(
            select(FeeSchedule)
            .where(FeeSchedule.product_id == product_id, FeeSchedule.active_from <= at)
            .order_by(FeeSchedule.active_from.desc())
            .limit(1)
        )
        return res.scalars().first()

