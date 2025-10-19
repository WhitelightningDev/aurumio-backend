from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_admin_user, get_current_user, get_db
from app.models.offer_tx import PendingTransaction
from app.repositories.offer_tx import PendingTxRepository
from app.schemas.transaction import PendingTxPublic, PaymentMarkRequest, ShipmentMarkRequest
from app.services.transaction import TransactionService


router = APIRouter()


@router.get("/pending", response_model=list[PendingTxPublic], summary="My pending transactions")
async def my_pending(current=Depends(get_current_user), db: AsyncSession = Depends(get_db), limit: int = 50, offset: int = 0):
    uid = current["id"]
    # Pending txs involving offers owned by user
    from app.models.offer_tx import Offer
    res = await db.execute(
        select(PendingTransaction)
        .join(Offer, PendingTransaction.seller_offer_id == Offer.id, isouter=True)
        .where(Offer.user_id == uid)
    )
    items1 = res.scalars().all()
    res = await db.execute(
        select(PendingTransaction)
        .join(Offer, PendingTransaction.buyer_offer_id == Offer.id, isouter=True)
        .where(Offer.user_id == uid)
    )
    items2 = res.scalars().all()
    items = list({i.id: i for i in [*items1, *items2]}.values())
    return items[offset : offset + limit]


@router.get("/history", response_model=list[PendingTxPublic], summary="My transaction history")
async def history(current=Depends(get_current_user), db: AsyncSession = Depends(get_db), limit: int = 50, offset: int = 0):
    # Return all pending transactions where user participated (buyer or seller)
    from app.models.offer_tx import Offer
    uid = current["id"]
    res = await db.execute(
        select(PendingTransaction)
        .join(Offer, PendingTransaction.seller_offer_id == Offer.id, isouter=True)
        .where(Offer.user_id == uid)
        .order_by(PendingTransaction.created_at.desc())
    )
    items1 = res.scalars().all()
    res = await db.execute(
        select(PendingTransaction)
        .join(Offer, PendingTransaction.buyer_offer_id == Offer.id, isouter=True)
        .where(Offer.user_id == uid)
        .order_by(PendingTransaction.created_at.desc())
    )
    items2 = res.scalars().all()
    items = list({i.id: i for i in [*items1, *items2]}.values())
    return items[offset : offset + limit]


@router.get("/receipts/{tx_id}", summary="Receipt: fees snapshot and timestamps")
async def receipt(tx_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    tx = await PendingTxRepository(db).get_by_id(tx_id)
    if not tx:
        return JSONResponse(status_code=404, content={"code": "NOT_FOUND", "message": "Transaction not found"})
    # Ensure participant or admin
    from app.models.offer_tx import Offer
    seller_offer = await db.get(Offer, tx.seller_offer_id) if tx.seller_offer_id else None
    buyer_offer = await db.get(Offer, tx.buyer_offer_id) if tx.buyer_offer_id else None
    if not current.get("is_superuser") and not (
        (seller_offer and seller_offer.user_id == current.get("id")) or (buyer_offer and buyer_offer.user_id == current.get("id"))
    ):
        return JSONResponse(status_code=403, content={"code": "FORBIDDEN", "message": "Not allowed"})
    # Build simple receipt response
    return {
        "id": tx.id,
        "qty": tx.qty,
        "price_per_unit_gross": float(tx.price_per_unit_gross),
        "buyer_net_to_seller_per_unit": float(tx.buyer_net_to_seller_per_unit),
        "fees_snapshot": tx.fees_snapshot_json,
        "state": tx.state,
    }


@router.get("/{tx_id}", response_model=PendingTxPublic, summary="Transaction detail (role-scoped)")
async def get_tx(tx_id: str, db: AsyncSession = Depends(get_db), current=Depends(get_current_user)):
    tx = await PendingTxRepository(db).get_by_id(tx_id)
    assert tx
    # role-scoped: admin or participant
    from app.models.offer_tx import Offer
    seller_offer = await db.get(Offer, tx.seller_offer_id) if tx.seller_offer_id else None
    buyer_offer = await db.get(Offer, tx.buyer_offer_id) if tx.buyer_offer_id else None
    allowed = False
    if current.get("is_superuser"):
        allowed = True
    if seller_offer and seller_offer.user_id == current.get("id"):
        allowed = True
    if buyer_offer and buyer_offer.user_id == current.get("id"):
        allowed = True
    if not allowed:
        return JSONResponse(status_code=403, content={"code": "FORBIDDEN", "message": "Not allowed"})
    return tx


@router.post("/{tx_id}/pay", response_model=PendingTxPublic, summary="Mark transaction paid (idempotent)")
async def mark_paid(tx_id: str, payload: PaymentMarkRequest, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = PendingTxRepository(db)
    tx = await repo.get_by_id(tx_id)
    assert tx
    svc = TransactionService(db)
    tx = await svc.mark_paid(tx, amount=float(payload.amount), reference=payload.reference, proof_file_id=payload.proof_file_id, actor_user_id=current["id"])  # type: ignore[index]
    return tx


@router.post("/{tx_id}/ship", response_model=PendingTxPublic, summary="Mark shipped (RAM/PUDO)")
async def mark_shipped(tx_id: str, payload: ShipmentMarkRequest, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = PendingTxRepository(db)
    tx = await repo.get_by_id(tx_id)
    assert tx
    svc = TransactionService(db)
    tx = await svc.mark_shipped(tx, method=payload.method, tracking_number=payload.tracking_number, waybill_file_id=payload.waybill_file_id)
    return tx


@router.post("/{tx_id}/delivered", response_model=PendingTxPublic, summary="Buyer marks delivered")
async def mark_delivered(tx_id: str, current=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    repo = PendingTxRepository(db)
    tx = await repo.get_by_id(tx_id)
    assert tx
    svc = TransactionService(db)
    tx = await svc.mark_delivered(tx)
    return tx


@router.post("/{tx_id}/release", response_model=PendingTxPublic, summary="Admin releases funds to seller")
async def release(tx_id: str, amount: float, reference: str, admin=Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    repo = PendingTxRepository(db)
    tx = await repo.get_by_id(tx_id)
    assert tx
    # seller user is the owner of seller_offer
    from app.models.offer_tx import Offer
    seller_offer = await db.get(Offer, tx.seller_offer_id)
    seller_user_id = seller_offer.user_id if seller_offer else ""
    svc = TransactionService(db)
    tx = await svc.release_funds(tx, seller_user_id=seller_user_id, amount=amount, reference=reference, admin_user_id=admin["id"])  # type: ignore[index]
    return tx
