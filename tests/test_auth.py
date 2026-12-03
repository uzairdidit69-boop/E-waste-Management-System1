# tests/test_auth.py
"""Tests for the /api/auth endpoints, role-based validation, and /api/recyclers."""

import pytest
from httpx import AsyncClient
from tests.conftest import build_register_payload


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json=build_register_payload("alice@example.com", role="requester"),
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "requester"
    assert data["full_name"] == "Test Requester"
    assert data["phone_number"] == "+923001234567"
    assert "hashed_password" not in data
    assert "id" in data


@pytest.mark.asyncio
async def test_register_admin_disallowed(client: AsyncClient):
    """Registering as admin must be strictly rejected."""
    resp = await client.post(
        "/api/auth/register",
        json={"email": "hacker_admin@example.com", "password": "Secure123", "role": "admin"},
    )
    assert resp.status_code in (400, 422)


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = build_register_payload("bob@example.com", role="requester")
    await client.post("/api/auth/register", json=payload)
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_register_short_password(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json=build_register_payload("carol@example.com", role="requester", password="short"),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_requester_missing_required_fields(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json={"email": "missing_req@example.com", "password": "Secure123!", "role": "requester"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_phone_format(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json=build_register_payload("badphone@example.com", role="requester", phone_number="abc-123"),
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_collector_requires_phone_and_name(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json={"email": "col_missing@example.com", "password": "Secure123!", "role": "collector"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_recycler_requires_fields_and_unique_reg_number(client: AsyncClient):
    missing = await client.post(
        "/api/auth/register",
        json={"email": "rec_missing@example.com", "password": "Secure123!", "role": "recycler"},
    )
    assert missing.status_code == 422

    first = await client.post(
        "/api/auth/register",
        json=build_register_payload(
            "rec_unique1@example.com",
            role="recycler",
            registration_number="EPA-UNIQUE-99",
        ),
    )
    assert first.status_code == 201

    duplicate = await client.post(
        "/api/auth/register",
        json=build_register_payload(
            "rec_unique2@example.com",
            role="recycler",
            registration_number="EPA-UNIQUE-99",
        ),
    )
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json=build_register_payload("dave@example.com", role="requester"),
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "dave@example.com", "password": "Secure123!"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password_generic_error(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json=build_register_payload("eve@example.com", role="requester"),
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "eve@example.com", "password": "wrongpass"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Incorrect email or password"


@pytest.mark.asyncio
async def test_login_nonexistent_email_generic_error(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login",
        json={"email": "nobody_exists@example.com", "password": "Secure123"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Incorrect email or password"


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json=build_register_payload("frank@example.com", role="requester"),
    )
    login = await client.post(
        "/api/auth/login",
        json={"email": "frank@example.com", "password": "Secure123!"},
    )
    token = login.json()["access_token"]
    resp = await client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "frank@example.com"


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/users/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_collector_and_recycler_and_list_recyclers(client: AsyncClient):
    col_resp = await client.post(
        "/api/auth/register",
        json=build_register_payload("collector_reg@example.com", role="collector"),
    )
    assert col_resp.status_code == 201
    assert col_resp.json()["role"] == "collector"

    rec_resp = await client.post(
        "/api/auth/register",
        json=build_register_payload("recycler_reg@example.com", role="recycler"),
    )
    assert rec_resp.status_code == 201
    assert rec_resp.json()["role"] == "recycler"

    login = await client.post(
        "/api/auth/login",
        json={"email": "collector_reg@example.com", "password": "Secure123!"},
    )
    col_token = login.json()["access_token"]
    rec_list = await client.get("/api/recyclers", headers={"Authorization": f"Bearer {col_token}"})
    assert rec_list.status_code == 200
    items = rec_list.json()
    assert len(items) >= 1
    assert items[0]["institute_name"] is not None
    assert items[0]["registration_number"] is not None
