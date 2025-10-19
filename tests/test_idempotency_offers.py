import pytest


@pytest.mark.asyncio
async def test_idempotent_offers_post(client):
    # auth
    await client.post("/api/v1/auth/register", json={"account_name": "u", "cell_number": "+27820000000", "email": "idemo@example.com", "password": "secret12345"})
    r = await client.post("/api/v1/auth/login", json={"email": "idemo@example.com", "password": "secret12345"})
    token = r.json()["access_token"]

    # ensure products seeded
    rp = await client.get("/api/v1/market/products")
    if not rp.json():
        from scripts.seed import main as seed_main
        await seed_main()  # type: ignore
        rp = await client.get("/api/v1/market/products")
    product_id = rp.json()[0]["id"]

    idem = "offer-key-1"
    payload = {"side": "SELL", "product_id": product_id, "price_per_unit_gross": 123.45, "qty_total": 1}
    r1 = await client.post("/api/v1/offers/", headers={"Authorization": f"Bearer {token}", "Idempotency-Key": idem}, json=payload)
    assert r1.status_code == 200
    id1 = r1.json()["id"]
    r2 = await client.post("/api/v1/offers/", headers={"Authorization": f"Bearer {token}", "Idempotency-Key": idem}, json=payload)
    assert r2.status_code == 200
    assert r2.headers.get("X-Idempotent-Replayed") == "true"
    assert r2.json()["id"] == id1

    # Only one offer exists for user
    r = await client.get("/api/v1/offers?mine=true", headers={"Authorization": f"Bearer {token}"})
    items = r.json()["items"]
    assert len(items) == 1

