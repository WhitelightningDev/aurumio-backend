import pytest


@pytest.mark.asyncio
async def test_register_login_me(client):
    # Register
    r = await client.post(
        "/api/v1/auth/register",
        json={
            "account_name": "User One",
            "cell_number": "+27821234567",
            "email": "user1@example.com",
            "password": "secret123",
        },
    )
    assert r.status_code == 200, r.text
    user = r.json()
    assert user["email"] == "user1@example.com"

    # Login
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "user1@example.com", "password": "secret123"},
    )
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]

    # Me
    r = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    me = r.json()
    assert me["email"] == "user1@example.com"
