from __future__ import annotations

import datetime as dt
from sqlalchemy import DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class MarketPrice(Base, TimestampMixin):
    __tablename__ = "market_prices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True)
    price_zar: Mapped[float] = mapped_column(Numeric(18, 2))
    source: Mapped[str] = mapped_column(String(64))

    product = relationship("Product")


class FeeSchedule(Base, TimestampMixin):
    __tablename__ = "fee_schedules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id", ondelete="CASCADE"), index=True)
    buyer_fixed: Mapped[float] = mapped_column(Numeric(18, 2), default=0)
    buyer_percent: Mapped[float] = mapped_column(Numeric(6, 4), default=0)
    seller_fixed: Mapped[float] = mapped_column(Numeric(18, 2), default=0)
    seller_percent: Mapped[float] = mapped_column(Numeric(6, 4), default=0)
    active_from: Mapped[dt.datetime] = mapped_column(DateTime(timezone=False))

    product = relationship("Product")

