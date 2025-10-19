from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.fees import FeeScheduleRepository


def q2(v: Decimal | int | float | str) -> Decimal:
    return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class FeeSnapshot:
    buyer_fixed: Decimal
    buyer_percent: Decimal
    seller_fixed: Decimal
    seller_percent: Decimal


class FeesService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = FeeScheduleRepository(session)

    async def get_snapshot(self, product_id: str) -> FeeSnapshot:
        fs = await self.repo.get_active_for_product(product_id)
        if not fs:
            return FeeSnapshot(Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0"))
        return FeeSnapshot(
            buyer_fixed=q2(fs.buyer_fixed),
            buyer_percent=Decimal(str(fs.buyer_percent)),
            seller_fixed=q2(fs.seller_fixed),
            seller_percent=Decimal(str(fs.seller_percent)),
        )

    @staticmethod
    def buyer_effective(snapshot: FeeSnapshot, gross: Decimal) -> Decimal:
        return q2(snapshot.buyer_fixed + (snapshot.buyer_percent * gross))

    @staticmethod
    def seller_effective(snapshot: FeeSnapshot, gross: Decimal) -> Decimal:
        return q2(snapshot.seller_fixed + (snapshot.seller_percent * gross))

