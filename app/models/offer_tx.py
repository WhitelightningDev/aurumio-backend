from __future__ import annotations

from enum import Enum
from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class OfferSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OfferStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"


class Offer(Base, TimestampMixin):
    __tablename__ = "offers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True)
    side: Mapped[str] = mapped_column(String(8))
    qty_total: Mapped["Decimal"] = mapped_column(Numeric(18, 3))
    qty_remaining: Mapped["Decimal"] = mapped_column(Numeric(18, 3))
    price_per_unit_gross: Mapped["Decimal"] = mapped_column(Numeric(18, 2))
    seller_net_per_unit: Mapped["Decimal"] = mapped_column(Numeric(18, 2))
    buyer_net_to_seller_per_unit: Mapped["Decimal"] = mapped_column(Numeric(18, 2))
    status: Mapped[str] = mapped_column(String(24), index=True, default=OfferStatus.ACTIVE.value)

    user = relationship("User")
    product = relationship("Product")


Index("ix_offers_product_side_price", Offer.product_id, Offer.side, Offer.price_per_unit_gross.desc())


class TxState(str, Enum):
    MATCHED = "MATCHED"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    RELEASED = "RELEASED"


class PendingTransaction(Base, TimestampMixin):
    __tablename__ = "pending_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    buyer_offer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    seller_offer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("offers.id", ondelete="SET NULL"), nullable=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True)
    qty: Mapped["Decimal"] = mapped_column(Numeric(18, 3))
    price_per_unit_gross: Mapped["Decimal"] = mapped_column(Numeric(18, 2))
    buyer_net_to_seller_per_unit: Mapped["Decimal"] = mapped_column(Numeric(18, 2))
    fees_snapshot_json: Mapped[str] = mapped_column(String(4096))
    state: Mapped[str] = mapped_column(String(16), index=True, default=TxState.MATCHED.value)

    buyer_offer = relationship("Offer", foreign_keys=[buyer_offer_id])
    seller_offer = relationship("Offer", foreign_keys=[seller_offer_id])
    product = relationship("Product")


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    pending_tx_id: Mapped[str] = mapped_column(String(36), ForeignKey("pending_transactions.id", ondelete="CASCADE"), index=True)
    amount: Mapped[float] = mapped_column(Numeric(18, 2))
    reference: Mapped[str] = mapped_column(String(64))
    proof_file_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("files.id", ondelete="SET NULL"), nullable=True)
    marked_paid_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))


class ShipmentMethod(str, Enum):
    PUDO = "PUDO"
    RAM = "RAM"


class Shipment(Base, TimestampMixin):
    __tablename__ = "shipments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    pending_tx_id: Mapped[str] = mapped_column(String(36), ForeignKey("pending_transactions.id", ondelete="CASCADE"), index=True)
    method: Mapped[str] = mapped_column(String(8))
    tracking_number: Mapped[str] = mapped_column(String(64))
    waybill_file_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("files.id", ondelete="SET NULL"), nullable=True)
    shipped_at: Mapped[str | None] = mapped_column(DateTime(timezone=False), nullable=True)
    delivered_at: Mapped[str | None] = mapped_column(DateTime(timezone=False), nullable=True)


class Payout(Base, TimestampMixin):
    __tablename__ = "payouts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    pending_tx_id: Mapped[str] = mapped_column(String(36), ForeignKey("pending_transactions.id", ondelete="CASCADE"), index=True)
    seller_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    amount: Mapped[float] = mapped_column(Numeric(18, 2))
    paid_at: Mapped[str | None] = mapped_column(DateTime(timezone=False), nullable=True)
    reference: Mapped[str] = mapped_column(String(64))
