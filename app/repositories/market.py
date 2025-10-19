from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.pricing import MarketPrice


class MarketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def latest_prices(self) -> list[MarketPrice]:
        # simplistic: pick max(created_at) per product
        from sqlalchemy import func

        sub = (
            select(MarketPrice.product_id, func.max(MarketPrice.created_at).label("mx"))
            .group_by(MarketPrice.product_id)
            .subquery()
        )
        res = await self.session.execute(
            select(MarketPrice).join(
                sub,
                (MarketPrice.product_id == sub.c.product_id) & (MarketPrice.created_at == sub.c.mx),
            )
        )
        return list(res.scalars().all())

