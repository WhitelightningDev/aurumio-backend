import pytest


async def _auth_token(client, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"account_name": email.split("@")[0], "cell_number": "+27821234567", "email": email, "password": "secret12345"},
    )
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": "secret12345"})
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_offer_match_and_idempotency_mark_paid(client):
    # seed product and zero fees
    from app.db.session import get_engine
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm import sessionmaker
    from app.models.product import Product
    from app.models.pricing import FeeSchedule
    from datetime import datetime, timedelta
    import uuid

    engine = get_engine()
    async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with async_session() as db:
        # create product if not exists
        code = "KRUG_GOLD_1OZ"
        res = await db.execute(__import__("sqlalchemy").select(Product).where(Product.code == code))
        prod = res.scalars().first()
        if not prod:
            prod = Product(id=str(uuid.uuid4()), name="1 oz Krugerrand (Gold)", code=code, unit="1oz")
            db.add(prod)
        # zero fee schedule
        fs = FeeSchedule(id=str(uuid.uuid4()), product_id=prod.id, buyer_fixed=0, buyer_percent=0, seller_fixed=0, seller_percent=0, active_from=datetime.utcnow()-timedelta(days=1))
        db.add(fs)
    await db.commit()

    seller_token = await _auth_token(client, "seller@example.com")
    buyer_token = await _auth_token(client, "buyer@example.com")

    # Fetch product id
    r = await client.get("/api/v1/market/products")
    assert r.status_code == 200
    products = r.json()
    prod = next(p for p in products if p["code"] == "KRUG_GOLD_1OZ")
    product_id = prod["id"]

    # Seller creates a SELL offer for 3 units @ 50000
    r = await client.post(
        "/api/v1/offers/",
        headers={"Authorization": f"Bearer {seller_token}"},
        json={"side": "SELL", "product_id": product_id, "price_per_unit_gross": 50000, "qty_total": 3},
    )
    assert r.status_code == 200, r.text
    offer = r.json()
    assert offer["qty_remaining"] == 3

    # Buyer creates a BUY offer for 2 units at gross 50000, net-to-seller 50000 (fees zero), matching SELL gross
    r = await client.post(
        "/api/v1/offers/",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={"side": "BUY", "product_id": product_id, "price_per_unit_gross": 50000, "qty_total": 2},
    )
    assert r.status_code == 200, r.text

    # After match, seller offer should have 1 remaining
    r = await client.get(f"/api/v1/offers/{offer['id']}")
    assert r.status_code == 200
    off = r.json()
    assert off["qty_remaining"] == 1

    # List buyer pending transactions; should include 1 ptx of qty 2
    r = await client.get("/api/v1/transactions/pending", headers={"Authorization": f"Bearer {buyer_token}"})
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 1
    ptx = items[0]
    assert ptx["qty"] == 2

    # Mark paid idempotently
    idem_key = "markpaid-key-xyz"
    r = await client.post(
        f"/api/v1/transactions/{ptx['id']}/pay",
        headers={"Authorization": f"Bearer {buyer_token}", "Idempotency-Key": idem_key},
        json={"amount": 100000, "reference": "REF123"},
    )
    assert r.status_code == 200
    r2 = await client.post(
        f"/api/v1/transactions/{ptx['id']}/pay",
        headers={"Authorization": f"Bearer {buyer_token}", "Idempotency-Key": idem_key},
        json={"amount": 100000, "reference": "REF123"},
    )
    assert r2.status_code == 200
    assert r2.headers.get("X-Idempotent-Replayed") == "true"
