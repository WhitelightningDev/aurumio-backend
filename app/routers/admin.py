from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_admin_user, get_db
from app.models.offer_tx import Offer, PendingTransaction, TxState
from app.models.user import User
from app.models.product import Product
from app.models.pricing import FeeSchedule
from app.models.banking import AdminBankAccount
from uuid import uuid4
from app.schemas.product import ProductPublic
from app.schemas.fees import FeeScheduleCreate, FeeScheduleUpdate, FeeSchedulePublic
from app.schemas.banking import AdminBankCreate, AdminBankUpdate, AdminBankPublic


router = APIRouter()


@router.get("/stats")
async def stats(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    uc = (await db.execute(select(User).where(User.is_active == True))).scalars().all()  # noqa: E712
    oc = (await db.execute(select(Offer))).scalars().all()
    tc = (await db.execute(select(PendingTransaction))).scalars().all()
    return {"users": len(uc), "offers": len(oc), "pending_transactions": len(tc)}


# Products
@router.get("/products", response_model=list[ProductPublic])
async def admin_products(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Product).order_by(Product.code.asc()))
    return list(res.scalars().all())


@router.post("/products", response_model=ProductPublic)
async def admin_product_add(payload: ProductPublic, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    p = Product(id=str(uuid4()), name=payload.name, code=payload.code, unit=payload.unit, is_active=payload.is_active)
    db.add(p)
    await db.commit()
    return p


@router.patch("/products/{product_id}", response_model=ProductPublic)
async def admin_product_patch(product_id: str, payload: ProductPublic, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    p = await db.get(Product, product_id)
    assert p
    for f in ["name", "code", "unit", "is_active"]:
        setattr(p, f, getattr(payload, f))
    await db.commit()
    return p


# Fees
@router.get("/fees", response_model=list[FeeSchedulePublic])
async def admin_fees(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(FeeSchedule).order_by(FeeSchedule.active_from.desc()))
    return list(res.scalars().all())


@router.post("/fees", response_model=FeeSchedulePublic)
async def admin_fee_add(payload: FeeScheduleCreate, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    fs = FeeSchedule(id=str(uuid4()), **payload.dict())
    db.add(fs)
    await db.commit()
    return fs


@router.patch("/fees/{fee_id}", response_model=FeeSchedulePublic)
async def admin_fee_patch(fee_id: str, payload: FeeScheduleUpdate, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    fs = await db.get(FeeSchedule, fee_id)
    assert fs
    for k, v in payload.dict(exclude_unset=True).items():
        setattr(fs, k, v)
    await db.commit()
    return fs


# Admin bank accounts
@router.get("/bank-accounts", response_model=list[AdminBankPublic])
async def admin_banks(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(AdminBankAccount).order_by(AdminBankAccount.created_at.desc()))
    return list(res.scalars().all())


@router.post("/bank-accounts", response_model=AdminBankPublic)
async def admin_bank_add(payload: AdminBankCreate, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    b = AdminBankAccount(id=str(uuid4()), **payload.dict())
    db.add(b)
    await db.commit()
    return b


@router.patch("/bank-accounts/{bank_id}", response_model=AdminBankPublic)
async def admin_bank_patch(bank_id: str, payload: AdminBankUpdate, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    b = await db.get(AdminBankAccount, bank_id)
    assert b
    for k, v in payload.dict(exclude_unset=True).items():
        setattr(b, k, v)
    await db.commit()
    return b


# Admin lists
@router.get("/offers")
async def admin_offers(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Offer).order_by(Offer.created_at.desc()).limit(200))
    return [
        {
            "id": o.id,
            "product_id": o.product_id,
            "side": o.side,
            "qty_remaining": o.qty_remaining,
            "price_per_unit_gross": float(o.price_per_unit_gross),
            "status": o.status,
        }
        for o in res.scalars().all()
    ]


@router.get("/transactions")
async def admin_transactions(state: str | None = None, product_id: str | None = None, date_from: str | None = None, date_to: str | None = None, limit: int = 50, offset: int = 0, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    clauses = []
    if state:
        clauses.append(PendingTransaction.state == state)
    if product_id:
        clauses.append(PendingTransaction.product_id == product_id)
    q = select(PendingTransaction)
    if clauses:
        q = q.where(and_(*clauses))
    q = q.order_by(PendingTransaction.created_at.desc())
    res = await db.execute(q.limit(limit).offset(offset))
    return list(res.scalars().all())


@router.get("/transactions/{tx_id}")
async def admin_tx_detail(tx_id: str, _: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    return await db.get(PendingTransaction, tx_id)


@router.post("/transactions/{tx_id}/release")
async def admin_tx_release(tx_id: str, amount: float, reference: str, admin=Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    from app.services.transaction import TransactionService
    from app.models.offer_tx import Offer
    tx = await db.get(PendingTransaction, tx_id)
    assert tx
    seller_offer = await db.get(Offer, tx.seller_offer_id)
    seller_user_id = seller_offer.user_id if seller_offer else ""
    svc = TransactionService(db)
    await svc.release_funds(tx, seller_user_id=seller_user_id, amount=amount, reference=reference, admin_user_id=admin["id"])  # type: ignore[index]
    return tx


@router.get("/reports/summary")
async def admin_summary(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    total_txs = (await db.execute(select(func.count()).select_from(PendingTransaction))).scalar_one()
    total_offers = (await db.execute(select(func.count()).select_from(Offer))).scalar_one()
    return {"offers": int(total_offers), "transactions": int(total_txs)}


@router.get("/audit")
async def admin_audit(_: dict = Depends(get_admin_user), db: AsyncSession = Depends(get_db)):
    from app.models.audit import AuditLog

    res = await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(200))
    return list(res.scalars().all())


@router.get("/notifications/templates")
async def admin_notifications_templates(_: dict = Depends(get_admin_user)):
    # Stub templates
    return [
        {"code": "MATCHED", "subject": "Order matched", "body": "Your order matched."},
        {"code": "PAID", "subject": "Payment received", "body": "Buyer marked paid."},
    ]


@router.post("/notifications/templates")
async def admin_notifications_templates_create(_: dict = Depends(get_admin_user)):
    # Stub create
    return {"ok": True}
