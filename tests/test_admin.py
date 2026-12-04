# tests/test_admin.py
"""Tests for the /api/admin endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import UserRole
from tests.conftest import build_register_payload, create_user_direct


@pytest.mark.asyncio
async def test_admin_overview_forbidden_for_non_admins(client: AsyncClient):
    """Non-admin roles cannot access /api/admin/overview or user status control."""
    await client.post(
        "/api/auth/register",
        json=build_register_payload("nonadmin_req@example.com", role="requester"),
    )
    login = await client.post(
        "/api/auth/login",
        json={"email": "nonadmin_req@example.com", "password": "Secure123!"},
    )
    token = login.json()["access_token"]

    resp = await client.get("/api/admin/overview", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403

    patch_resp = await client.patch(
        "/api/admin/users/1/status",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert patch_resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_overview_and_user_status_control(
    client: AsyncClient, db_session: AsyncSession
):
    """Admin can view full platform overview and toggle user active status."""
    admin_user, admin_token = await create_user_direct(
        db_session, "boss_admin@example.com", UserRole.ADMIN
    )

    # Create area, requester, collector, recycler, and a request
    area_resp = await client.post(
        "/api/areas",
        json={"name": "Admin Hub Zone", "description": "Central zone"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    area_id = area_resp.json()["id"]

    reg_resp = await client.post(
        "/api/auth/register",
        json=build_register_payload("req_admin_view@example.com", role="requester"),
    )
    req_user_id = reg_resp.json()["id"]
    req_login = await client.post(
        "/api/auth/login",
        json={"email": "req_admin_view@example.com", "password": "Secure123!"},
    )
    req_token = req_login.json()["access_token"]

    await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Server UPS"},
        headers={"Authorization": f"Bearer {req_token}"},
    )

    overview = await client.get(
        "/api/admin/overview",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert overview.status_code == 200
    body = overview.json()
    assert body["summary"]["total_users"] >= 2
    assert body["summary"]["total_areas"] >= 1
    assert body["summary"]["total_requests"] >= 1
    assert body["summary"]["pending_requests"] >= 1
    assert all("hashed_password" not in u for u in body["users"])
    assert body["requests"][0]["requester"]["full_name"] == "Test Requester"

    # Admin cannot deactivate themselves
    self_disable = await client.patch(
        f"/api/admin/users/{admin_user.id}/status",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert self_disable.status_code == 400

    # Admin can deactivate and reactivate another user
    disable_resp = await client.patch(
        f"/api/admin/users/{req_user_id}/status",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert disable_resp.status_code == 200
    assert disable_resp.json()["is_active"] is False

    enable_resp = await client.patch(
        f"/api/admin/users/{req_user_id}/status",
        json={"is_active": True},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert enable_resp.status_code == 200
    assert enable_resp.json()["is_active"] is True
