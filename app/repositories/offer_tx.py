from __future__ import annotations

from typing import Optional

from sqlalchemy import Select, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.offer_tx import Offer, OfferStatus, OfferSide, PendingTransaction


class OfferRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def base_query(self) -> Select[Offer]:
        return select(Offer)

    async def get_by_id(self, offer_id: str) -> Optional[Offer]:
        return await self.session.get(Offer, offer_id)

    async def add(self, offer: Offer) -> Offer:
        self.session.add(offer)
        await self.session.flush()
        return offer

    async def save(self, offer: Offer) -> Offer:
        await self.session.flush()
        return offer


class PendingTxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, tx: PendingTransaction) -> PendingTransaction:
        self.session.add(tx)
        await self.session.flush()
        return tx

    async def get_by_id(self, tx_id: str) -> Optional[PendingTransaction]:
        return await self.session.get(PendingTransaction, tx_id)

