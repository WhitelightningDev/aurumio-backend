from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.core.rate_limit import rate_limit_public
from app.repositories.product import ProductRepository
from app.schemas.product import ProductPublic
from app.schemas.market import MarketPricePublic, ActiveOrderRow
from app.repositories.market import MarketRepository
from app.models.offer_tx import Offer, OfferStatus
from sqlalchemy import select


router = APIRouter()


@router.get("/products", response_model=list[ProductPublic], summary="List active products", dependencies=[Depends(rate_limit_public)])
async def products(db: AsyncSession = Depends(get_db)):
    repo = ProductRepository(db)
    # simple list all active
    from app.models.product import Product

    res = await db.execute(select(Product).where(Product.is_active == True).order_by(Product.code.asc()))  # noqa: E712
    return list(res.scalars().all())


@router.get("/prices", response_model=list[MarketPricePublic], summary="Latest market prices", dependencies=[Depends(rate_limit_public)])
async def prices(db: AsyncSession = Depends(get_db)):
    rows = await MarketRepository(db).latest_prices()
    return [MarketPricePublic(product_id=r.product_id, price_zar=float(r.price_zar), source=r.source) for r in rows]


@router.get("/active-orders", response_model=list[ActiveOrderRow], summary="Anonymised active orders", dependencies=[Depends(rate_limit_public)])
async def active_orders(db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(Offer).where(Offer.status.in_([OfferStatus.ACTIVE.value, OfferStatus.PARTIALLY_FILLED.value]))
        .order_by(Offer.created_at.desc())
        .limit(200)
    )
    items = []
    for o in res.scalars().all():
        total = float(o.price_per_unit_gross) * int(o.qty_remaining)
        items.append(
            ActiveOrderRow(
                product_id=o.product_id,
                side=o.side,
                qty_remaining=o.qty_remaining,
                price_per_unit_gross=float(o.price_per_unit_gross),
                total_value=total,
                status=o.status,
            )
        )
    return items
