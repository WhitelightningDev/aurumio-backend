import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker

from app.db.session import get_engine
from app.models.product import Product
from app.models.pricing import FeeSchedule


async def auth_token(client, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={
            "account_name": email.split("@")[0],
            "cell_number": "+27821234567",
            "email": email,
            "password": "secret12345",
        },
    )
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": "secret12345"})
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_matching_rounding_and_invalid_transitions(client):
    # seed single product + zero fee
    engine = get_engine()
    async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with async_session() as db:
        code = "KRUG_GOLD_1OZ"
        res = await db.execute(__import__("sqlalchemy").select(Product).where(Product.code == code))
        prod = res.scalars().first()
        if not prod:
            prod = Product(id=str(uuid.uuid4()), name="1 oz Krugerrand (Gold)", code=code, unit="1oz")
            db.add(prod)
        fs = FeeSchedule(
            id=str(uuid.uuid4()),
            product_id=prod.id,
            buyer_fixed=0,
            buyer_percent=0,
            seller_fixed=0,
            seller_percent=0,
            active_from=datetime.utcnow() - timedelta(days=1),
        )
        db.add(fs)
        await db.commit()

    seller = await auth_token(client, "seller2@example.com")
    buyer = await auth_token(client, "buyer2@example.com")

    # get product id
    r = await client.get("/api/v1/market/products")
    prod_id = next(p["id"] for p in r.json() if p["code"] == "KRUG_GOLD_1OZ")

    # SELL at 100.005 -> rounds to 100.01, qty 2
    r = await client.post(
        "/api/v1/offers/",
        headers={"Authorization": f"Bearer {seller}"},
        json={"side": "SELL", "product_id": prod_id, "price_per_unit_gross": "100.005", "qty_total": "2"},
    )
    assert r.status_code == 200, r.text
    sell = r.json()

    # BUY at 100.01, qty 1, should match 1 unit
    r = await client.post(
        "/api/v1/offers/",
        headers={"Authorization": f"Bearer {buyer}"},
        json={"side": "BUY", "product_id": prod_id, "price_per_unit_gross": "100.01", "qty_total": "1"},
    )
    assert r.status_code == 200, r.text

    # seller offer now partially filled, remaining 1
    r = await client.get(f"/api/v1/offers/{sell['id']}")
    assert r.status_code == 200
    rem = r.json()["qty_remaining"]
    assert float(rem) == 1.0

    # list buyer pending and attempt invalid transition: ship before pay -> 422
    r = await client.get("/api/v1/transactions/pending", headers={"Authorization": f"Bearer {buyer}"})
    assert r.status_code == 200
    ptx = r.json()[0]
    r = await client.post(
        f"/api/v1/transactions/{ptx['id']}/ship",
        headers={"Authorization": f"Bearer {buyer}"},
        json={"method": "RAM", "tracking_number": "T1"},
    )
    assert r.status_code == 422
