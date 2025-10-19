from __future__ import annotations

import datetime as dt
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.offer_tx import PendingTransaction, TxState, Payment, Shipment, ShipmentMethod, Payout
from app.repositories.offer_tx import PendingTxRepository
from app.models.audit import AuditLog
from app.core.errors import AppError


class TransactionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.ptxs = PendingTxRepository(session)

    async def mark_paid(self, tx: PendingTransaction, *, amount: float, reference: str, proof_file_id: str | None, actor_user_id: str) -> PendingTransaction:
        if tx.state != TxState.MATCHED.value:
            raise AppError("INVALID_STATE", "Cannot mark paid from current state", status_code=422)
        pay = Payment(
            id=str(uuid4()),
            pending_tx_id=tx.id,
            amount=amount,
            reference=reference,
            proof_file_id=proof_file_id,
            marked_paid_by=actor_user_id,
        )
        self.session.add(pay)
        tx.state = TxState.PAID.value
        await self.session.commit()
        return tx

    async def mark_shipped(self, tx: PendingTransaction, *, method: str, tracking_number: str, waybill_file_id: str | None) -> PendingTransaction:
        if tx.state != TxState.PAID.value:
            raise AppError("INVALID_STATE", "Cannot mark shipped from current state", status_code=422)
        ship = Shipment(
            id=str(uuid4()),
            pending_tx_id=tx.id,
            method=method,
            tracking_number=tracking_number,
            waybill_file_id=waybill_file_id,
            shipped_at=dt.datetime.utcnow(),
        )
        self.session.add(ship)
        tx.state = TxState.SHIPPED.value
        await self.session.commit()
        return tx

    async def mark_delivered(self, tx: PendingTransaction) -> PendingTransaction:
        if tx.state != TxState.SHIPPED.value:
            raise AppError("INVALID_STATE", "Cannot mark delivered from current state", status_code=422)
        tx.state = TxState.DELIVERED.value
        await self.session.commit()
        return tx

    async def release_funds(self, tx: PendingTransaction, *, seller_user_id: str, amount: float, reference: str, admin_user_id: str) -> PendingTransaction:
        if tx.state != TxState.DELIVERED.value:
            raise AppError("INVALID_STATE", "Cannot release from current state", status_code=422)
        p = Payout(
            id=str(uuid4()),
            pending_tx_id=tx.id,
            seller_user_id=seller_user_id,
            amount=amount,
            paid_at=dt.datetime.utcnow(),
            reference=reference,
        )
        self.session.add(p)
        tx.state = TxState.RELEASED.value
        self.session.add(
            AuditLog(
                id=str(uuid4()),
                actor_user_id=admin_user_id,
                action="RELEASE_FUNDS",
                entity="PendingTransaction",
                entity_id=tx.id,
                payload_json=f"{{'amount': {amount}, 'reference': '{reference}'}}",
            )
        )
        await self.session.commit()
        return tx
