from __future__ import annotations

import asyncio
import datetime as dt
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_engine, init_engine
from app.models.product import Product
from app.models.pricing import FeeSchedule
from app.models.banking import AdminBankAccount
from app.models.user import User
from app.models.offer_tx import Offer, OfferStatus


PRODUCTS = [
    ("1 oz Krugerrand (Gold)", "KRUG_GOLD_1OZ", "1oz"),
    ("1/10 oz Krugerrand (Gold)", "KRUG_GOLD_1_10OZ", "0.1oz"),
    ("1 oz Krugerrand (Silver)", "KRUG_SILVER_1OZ", "1oz"),
    ("1 oz Silver (Other)", "SILVER_1OZ_OTHER", "1oz"),
    ("1 kg Silver Bar", "SILVER_BAR_1KG", "1kg"),
    ("1 kg Silver Granules", "SILVER_GRANULES_1KG", "1kg"),
]


async def main() -> None:
    settings = get_settings()
    await init_engine(settings.DATABASE_URL)
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    from sqlalchemy.orm import sessionmaker

    async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with async_session() as db:
        for name, code, unit in PRODUCTS:
            res = await db.execute(select(Product).where(Product.code == code))
            p = res.scalars().first()
            if not p:
                p = Product(id=str(uuid.uuid4()), name=name, code=code, unit=unit)
                db.add(p)
                # zero fee schedule active yesterday
                fs = FeeSchedule(
                    id=str(uuid.uuid4()),
                    product_id=p.id,
                    buyer_fixed=0,
                    buyer_percent=0,
                    seller_fixed=0,
                    seller_percent=0,
                    active_from=dt.datetime.utcnow() - dt.timedelta(days=1),
                )
                db.add(fs)
        # Admin bank account
        res = await db.execute(select(AdminBankAccount))
        if not res.scalars().first():
            db.add(
                AdminBankAccount(
                    id=str(uuid.uuid4()),
                    bank_name="FNB",
                    account_name="AurumIO Escrow",
                    account_number="1234567890",
                    branch_code="250655",
                    reference_hint="AUR-<ORDER>",
                    is_active=True,
                )
            )

        # Demo seed user and offers
        res = await db.execute(select(User).where(User.email == "seed@example.com"))
        u = res.scalars().first()
        if not u:
            u = User(
                id=str(uuid.uuid4()),
                role="USER",
                account_name="Seed User",
                email="seed@example.com",
                cell_number="+27820000000",
                hashed_password=None,
            )
            db.add(u)
        # create demo offers on first product
        first_prod = (await db.execute(select(Product).order_by(Product.code.asc()))).scalars().first()
        if first_prod:
            # avoid duplicates by checking an existing offer
            from sqlalchemy import select as _select
            exists = await db.execute(_select(Offer).where(Offer.user_id == u.id))
            if not exists.scalars().first():
                db.add(
                    Offer(
                        id=str(uuid.uuid4()),
                        user_id=u.id,
                        product_id=first_prod.id,
                        side="SELL",
                        qty_total=1,
                        qty_remaining=1,
                        price_per_unit_gross=100000,
                        seller_net_per_unit=100000,
                        buyer_net_to_seller_per_unit=100000,
                        status=OfferStatus.ACTIVE.value,
                    )
                )
        await db.commit()
    print("Seeded products and zero fee schedules.")


if __name__ == "__main__":
    asyncio.run(main())
