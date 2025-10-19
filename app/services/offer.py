from __future__ import annotations

from dataclasses import asdict
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.offer_tx import Offer, OfferSide, OfferStatus, PendingTransaction
from app.repositories.offer_tx import OfferRepository, PendingTxRepository
from app.repositories.product import ProductRepository
from app.services.fees import FeesService, q2
from app.utils.money import q3


class OfferService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.offers = OfferRepository(session)
        self.ptxs = PendingTxRepository(session)
        self.products = ProductRepository(session)
        self.fees = FeesService(session)

    async def create(self, *, user_id: str, product_id: str, side: str, price_per_unit_gross: Decimal, qty: Decimal | None = None, qty_total: Decimal | None = None) -> Offer:
        snap = await self.fees.get_snapshot(product_id)
        gross = q2(price_per_unit_gross)
        buyer_net = q2(gross - FeesService.buyer_effective(snap, gross))
        seller_net = q2(gross - FeesService.seller_effective(snap, gross))
        q = qty_total if qty_total is not None else (qty if qty is not None else Decimal("0"))
        # Enforce qty rules: granules allow 3dp else integers only
        product = await self.products.get_by_id(product_id)
        code = (product.code if product else "").upper()
        is_granules = "GRANULE" in code
        q = q3(q)
        if not is_granules and q != q.quantize(Decimal("0")):
            raise ValueError("Quantity must be an integer for this product")
        offer = Offer(
            id=str(uuid4()),
            user_id=user_id,
            product_id=product_id,
            side=side,
            qty_total=q,
            qty_remaining=q,
            price_per_unit_gross=gross,
            seller_net_per_unit=seller_net,
            buyer_net_to_seller_per_unit=buyer_net,
            status=OfferStatus.ACTIVE.value,
        )
        await self.offers.add(offer)
        await self._attempt_match(offer, fee_snapshot=asdict(snap))
        await self.session.commit()
        return offer

    async def _attempt_match(self, new_offer: Offer, *, fee_snapshot: dict) -> None:
        if new_offer.qty_remaining <= 0 or new_offer.status not in {OfferStatus.ACTIVE.value, OfferStatus.PARTIALLY_FILLED.value}:
            return
        tol = Decimal("0.005")
        if new_offer.side == OfferSide.SELL.value:
            target = Decimal(str(new_offer.price_per_unit_gross))
            # match BUY offers whose buyer_net_to_seller equals SELL gross (± tol), best price/time
            stmt = (
                select(Offer)
                .where(
                    Offer.product_id == new_offer.product_id,
                    Offer.side == OfferSide.BUY.value,
                    Offer.status == OfferStatus.ACTIVE.value,
                    Offer.buyer_net_to_seller_per_unit >= target - tol,
                    Offer.buyer_net_to_seller_per_unit <= target + tol,
                )
                .order_by(Offer.buyer_net_to_seller_per_unit.desc(), Offer.created_at.asc())
            )
            buyer_first = True
        else:
            target = Decimal(str(new_offer.buyer_net_to_seller_per_unit))
            # match SELL offers by price_per_unit_gross against new BUY net-to-seller
            stmt = (
                select(Offer)
                .where(
                    Offer.product_id == new_offer.product_id,
                    Offer.side == OfferSide.SELL.value,
                    Offer.status == OfferStatus.ACTIVE.value,
                    Offer.price_per_unit_gross >= target - tol,
                    Offer.price_per_unit_gross <= target + tol,
                )
                .order_by(Offer.price_per_unit_gross.asc(), Offer.created_at.asc())
            )
            buyer_first = False

        res = await self.session.execute(stmt)
        candidates = list(res.scalars().all())
        qty_to_fill = new_offer.qty_remaining
        for other in candidates:
            if qty_to_fill <= 0:
                break
            if other.qty_remaining <= 0:
                continue
            fill_qty = min(qty_to_fill, other.qty_remaining)
            # Create pending transaction
            if new_offer.side == OfferSide.SELL.value:
                buyer_offer_id = other.id
                seller_offer_id = new_offer.id
                unit_gross = new_offer.price_per_unit_gross
                unit_net_to_seller = other.buyer_net_to_seller_per_unit
            else:
                buyer_offer_id = new_offer.id
                seller_offer_id = other.id
                unit_gross = other.price_per_unit_gross
                unit_net_to_seller = new_offer.buyer_net_to_seller_per_unit

            ptx = PendingTransaction(
                id=str(uuid4()),
                buyer_offer_id=buyer_offer_id,
                seller_offer_id=seller_offer_id,
                product_id=new_offer.product_id,
                qty=fill_qty,
                price_per_unit_gross=unit_gross,
                buyer_net_to_seller_per_unit=unit_net_to_seller,
                fees_snapshot_json=str(fee_snapshot),
            )
            await self.ptxs.add(ptx)

            # Update quantities/statuses
            other.qty_remaining = q3(other.qty_remaining - fill_qty)
            if other.qty_remaining == 0:
                other.status = OfferStatus.FILLED.value
            else:
                other.status = OfferStatus.PARTIALLY_FILLED.value

            new_offer.qty_remaining = q3(new_offer.qty_remaining - fill_qty)
            qty_to_fill -= fill_qty
            if new_offer.qty_remaining == 0:
                new_offer.status = OfferStatus.FILLED.value
            else:
                new_offer.status = OfferStatus.PARTIALLY_FILLED.value

        await self.offers.save(new_offer)

    async def cancel(self, offer: Offer) -> Offer:
        offer.status = OfferStatus.CANCELLED.value
        await self.session.commit()
        return offer
