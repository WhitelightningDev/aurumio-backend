from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Select, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, get_db
from app.models.offer_tx import Offer, OfferStatus
from app.repositories.base import BaseRepository
from app.repositories.offer_tx import OfferRepository
from app.repositories.product import ProductRepository
from app.schemas.common import Page
from app.schemas.offer import OfferCreate, OfferPublic, OfferUpdate
from app.services.offer import OfferService


router = APIRouter()


@router.get("/", response_model=Page[OfferPublic], summary="List offers (public or mine)")
async def list_offers(
    product_id: Optional[str] = None,
    side: Optional[str] = None,
    status: Optional[str] = Query(default=OfferStatus.ACTIVE.value),
    mine: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    from app.core.deps import try_get_current_user
    current: dict | None = Depends(try_get_current_user),
):
    repo = OfferRepository(db)
    stmt: Select[Offer] = repo.base_query()
    clauses = []
    if product_id:
        clauses.append(Offer.product_id == product_id)
    if side:
        clauses.append(Offer.side == side)
    if status:
        clauses.append(Offer.status == status)
    if mine and current:
        clauses.append(Offer.user_id == current.get("id"))
    if clauses:
        stmt = stmt.where(and_(*clauses))
    stmt = stmt.order_by(Offer.created_at.desc(), Offer.id.desc())
    items, total = await BaseRepository(db).paginate(stmt, limit=limit, offset=offset)
    return Page[OfferPublic](items=items, total=total, limit=limit, offset=offset)


@router.post("/", response_model=OfferPublic, summary="Create offer and attempt match")
async def create_offer(payload: OfferCreate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    svc = OfferService(db)
    offer = await svc.create(
        user_id=current["id"],  # type: ignore[index]
        product_id=payload.product_id,
        side=payload.side,
        price_per_unit_gross=payload.price_per_unit_gross,
        qty=payload.qty_total,
    )
    return offer


@router.get("/{offer_id}", response_model=OfferPublic, summary="Get offer by id")
async def get_offer(offer_id: str, db: AsyncSession = Depends(get_db)):
    offer = await OfferRepository(db).get_by_id(offer_id)
    return offer


@router.patch("/{offer_id}", response_model=OfferPublic, summary="Patch offer price/qty/status with guards")
async def update_offer(offer_id: str, payload: OfferUpdate, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = OfferRepository(db)
    offer = await repo.get_by_id(offer_id)
    assert offer
    if offer.user_id != current["id"]:  # type: ignore[index]
        raise PermissionError("Forbidden")
    # Update price and/or qty_total if allowed, recompute nets and attempt match again
    from app.services.offer import OfferService
    svc = OfferService(db)
    # If qty_total is provided, ensure not below (qty_total - qty_remaining) filled
    if payload.qty_total is not None:
        filled = offer.qty_total - offer.qty_remaining
        if payload.qty_total < filled:
            from fastapi.responses import JSONResponse

            return JSONResponse(status_code=400, content={"code": "INVALID_QTY", "message": "qty_total less than already filled"})
        # adjust remaining by delta
        delta = payload.qty_total - offer.qty_total
        offer.qty_total = payload.qty_total
        offer.qty_remaining += delta
        if offer.qty_remaining < 0:
            offer.qty_remaining = 0
    if payload.price_per_unit_gross is not None:
        offer.price_per_unit_gross = payload.price_per_unit_gross
        # recompute nets based on current fees
        snap = await svc.fees.get_snapshot(offer.product_id)
        gross = offer.price_per_unit_gross
        offer.buyer_net_to_seller_per_unit = float((gross - float(snap.buyer_fixed) - float(snap.buyer_percent) * gross))
        offer.seller_net_per_unit = float((gross - float(snap.seller_fixed) - float(snap.seller_percent) * gross))
    if payload.status is not None:
        offer.status = payload.status
    # try match after update
    await svc._attempt_match(offer, fee_snapshot={})
    await db.commit()
    return offer


@router.post("/{offer_id}/cancel", response_model=OfferPublic, summary="Cancel an offer (not filled)")
async def cancel_offer(offer_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = OfferRepository(db)
    offer = await repo.get_by_id(offer_id)
    assert offer
    if offer.user_id != current["id"]:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=403, content={"code": "FORBIDDEN", "message": "Not your offer"})
    if offer.status == OfferStatus.FILLED.value:
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=400, content={"code": "ALREADY_FILLED", "message": "Offer already filled"})
    offer.status = OfferStatus.CANCELLED.value
    await db.commit()
    return offer
