# tests/test_pickup_requests.py
"""Tests for the /api/pickup-requests endpoints."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import UserRole
from tests.conftest import build_register_payload, create_user_direct


async def _register_login(client: AsyncClient, email: str, role: str = "requester", **overrides) -> str:
    """Register and immediately login a user; returns the JWT."""
    payload = build_register_payload(email, role=role, password="Secure123!", **overrides)
    reg_resp = await client.post("/api/auth/register", json=payload)
    assert reg_resp.status_code == 201, reg_resp.text
    resp = await client.post(
        "/api/auth/login",
        json={"email": email, "password": "Secure123!"},
    )
    return resp.json()["access_token"]


async def _create_area(client: AsyncClient, admin_token: str, name: str = "Test City") -> int:
    """Admin creates an area and returns its id."""
    resp = await client.post(
        "/api/areas",
        json={"name": name, "description": "A test area"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


# ──────────────────────────────────────────────
# List & Pagination endpoints
# ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_list_requests_requires_auth(client: AsyncClient):
    """Unauthenticated access to list endpoint should return 401."""
    resp = await client.get("/api/pickup-requests")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_requester_sees_only_own_requests(client: AsyncClient, db_session: AsyncSession):
    """A requester must only see their own requests, not others'."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_list@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR List Area")

    req1_token = await _register_login(client, "pr_user1@example.com", "requester")
    req2_token = await _register_login(client, "pr_user2@example.com", "requester")

    # user1 creates a request
    await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "User1 request"},
        headers={"Authorization": f"Bearer {req1_token}"},
    )

    # user2 creates a request
    await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "User2 request"},
        headers={"Authorization": f"Bearer {req2_token}"},
    )

    resp = await client.get(
        "/api/pickup-requests",
        headers={"Authorization": f"Bearer {req1_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    descriptions = [r["description"] for r in data]
    assert "User1 request" in descriptions
    assert "User2 request" not in descriptions


@pytest.mark.asyncio
async def test_collector_sees_pending_and_assigned(client: AsyncClient, db_session: AsyncSession):
    """A collector sees pending requests and their own accepted requests."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_coll@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Collector Area")

    req_token = await _register_login(client, "pr_requester_coll@example.com", "requester")
    col1_token = await _register_login(client, "pr_collector1@example.com", "collector")
    col2_token = await _register_login(client, "pr_collector2@example.com", "collector")

    # Create request 1 (pending)
    r1 = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Pending request 1"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    r1_id = r1.json()["id"]

    # Both collectors see pending request
    resp = await client.get("/api/pickup-requests", headers={"Authorization": f"Bearer {col1_token}"})
    assert any(r["id"] == r1_id for r in resp.json())

    # Collector 1 accepts request 1
    await client.patch(
        f"/api/pickup-requests/{r1_id}",
        json={"status": "accepted"},
        headers={"Authorization": f"Bearer {col1_token}"},
    )

    # Collector 1 still sees it (assigned to them)
    resp1 = await client.get("/api/pickup-requests", headers={"Authorization": f"Bearer {col1_token}"})
    assert any(r["id"] == r1_id for r in resp1.json())

    # Collector 2 does NOT see it (it's no longer pending and assigned to collector 1)
    resp2 = await client.get("/api/pickup-requests", headers={"Authorization": f"Bearer {col2_token}"})
    assert not any(r["id"] == r1_id for r in resp2.json())


@pytest.mark.asyncio
async def test_recycler_sees_all_requests(client: AsyncClient, db_session: AsyncSession):
    """A recycler should see all pickup requests (read-only)."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_rec@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Recycler Area")

    req_token = await _register_login(client, "pr_requester_rec@example.com", "requester")
    rec_token = await _register_login(client, "pr_recycler@example.com", "recycler")

    await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Recycler visibility test"},
        headers={"Authorization": f"Bearer {req_token}"},
    )

    resp = await client.get(
        "/api/pickup-requests",
        headers={"Authorization": f"Bearer {rec_token}"},
    )
    assert resp.status_code == 200
    descriptions = [r["description"] for r in resp.json()]
    assert "Recycler visibility test" in descriptions


# ──────────────────────────────────────────────
# Create endpoint
# ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_request_as_requester(client: AsyncClient, db_session: AsyncSession):
    """Requester can create a pickup request successfully."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_create@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Create Area")

    req_token = await _register_login(client, "pr_create_user@example.com", "requester")

    resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "2 old laptops"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["description"] == "2 old laptops"
    assert data["status"] == "pending"
    assert data["area_id"] == area_id


@pytest.mark.asyncio
async def test_create_request_as_collector_forbidden(client: AsyncClient, db_session: AsyncSession):
    """Collectors cannot create pickup requests (only requesters can)."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_nocreate@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR NoColl Area")

    col_token = await _register_login(client, "pr_col_create@example.com", "collector")

    resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id},
        headers={"Authorization": f"Bearer {col_token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_create_request_unauthenticated(client: AsyncClient):
    """Unauthenticated users cannot create requests."""
    resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": 1},
    )
    assert resp.status_code == 401


# ──────────────────────────────────────────────
# Get single endpoint
# ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_request_not_found(client: AsyncClient):
    """Fetching a non-existent request returns 404."""
    token = await _register_login(client, "pr_notfound@example.com", "collector")
    resp = await client.get(
        "/api/pickup-requests/99999",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_requester_cannot_access_others_request(client: AsyncClient, db_session: AsyncSession):
    """A requester cannot fetch another requester's individual request."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_access@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Access Area")

    req1_token = await _register_login(client, "pr_access1@example.com", "requester")
    req2_token = await _register_login(client, "pr_access2@example.com", "requester")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Private request"},
        headers={"Authorization": f"Bearer {req1_token}"},
    )
    request_id = create_resp.json()["id"]

    resp = await client.get(
        f"/api/pickup-requests/{request_id}",
        headers={"Authorization": f"Bearer {req2_token}"},
    )
    assert resp.status_code == 403


# ──────────────────────────────────────────────
# Update (PATCH) & State Machine endpoint
# ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_collector_can_accept_and_complete_request(client: AsyncClient, db_session: AsyncSession):
    """A collector can accept a pending request and mark it completed."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_accept@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Accept Area")

    req_token = await _register_login(client, "pr_req_accept@example.com", "requester")
    col_token = await _register_login(client, "pr_col_accept@example.com", "collector")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Accept me"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    request_id = create_resp.json()["id"]

    # Pending -> Accepted
    resp_accept = await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "accepted"},
        headers={"Authorization": f"Bearer {col_token}"},
    )
    assert resp_accept.status_code == 200
    assert resp_accept.json()["status"] == "accepted"

    # Accepted -> Completed
    resp_complete = await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "completed"},
        headers={"Authorization": f"Bearer {col_token}"},
    )
    assert resp_complete.status_code == 200
    assert resp_complete.json()["status"] == "completed"


@pytest.mark.asyncio
async def test_illegal_status_transitions_rejected(client: AsyncClient, db_session: AsyncSession):
    """Enforce state machine: illegal transitions return 409 Conflict."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_trans@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Transition Area")

    req_token = await _register_login(client, "pr_req_trans@example.com", "requester")
    col_token = await _register_login(client, "pr_col_trans@example.com", "collector")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    request_id = create_resp.json()["id"]

    # Pending directly to Completed is illegal
    bad_resp1 = await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "completed"},
        headers={"Authorization": f"Bearer {col_token}"},
    )
    assert bad_resp1.status_code == 409

    # Accept request
    await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "accepted"},
        headers={"Authorization": f"Bearer {col_token}"},
    )

    # Complete request
    await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "completed"},
        headers={"Authorization": f"Bearer {col_token}"},
    )

    # Completed to Cancelled is illegal
    bad_resp2 = await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "cancelled"},
        headers={"Authorization": f"Bearer {col_token}"},
    )
    assert bad_resp2.status_code == 409


@pytest.mark.asyncio
async def test_requester_can_cancel_own_request(client: AsyncClient, db_session: AsyncSession):
    """A requester can cancel their own pending request."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_cancel@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Cancel Area")

    req_token = await _register_login(client, "pr_req_cancel@example.com", "requester")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Cancel me"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    request_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "cancelled"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_requester_cannot_accept_request(client: AsyncClient, db_session: AsyncSession):
    """A requester cannot set status to 'accepted'."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_noacc@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR NoAcc Area")

    req_token = await _register_login(client, "pr_req_noacc@example.com", "requester")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    request_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/pickup-requests/{request_id}",
        json={"status": "accepted"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp.status_code == 403


# ──────────────────────────────────────────────
# Delete endpoint
# ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_admin_can_delete_request(client: AsyncClient, db_session: AsyncSession):
    """Admin can hard-delete a pickup request."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_delete@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR Delete Area")

    req_token = await _register_login(client, "pr_req_delete@example.com", "requester")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "Delete me"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    request_id = create_resp.json()["id"]

    del_resp = await client.delete(
        f"/api/pickup-requests/{request_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert del_resp.status_code == 204

    # Verify it's gone
    get_resp = await client.get(
        f"/api/pickup-requests/{request_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_requester_cannot_delete_request(client: AsyncClient, db_session: AsyncSession):
    """A requester cannot hard-delete a request (admin-only)."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_nodelete@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "PR NoDelete Area")

    req_token = await _register_login(client, "pr_req_nodelete@example.com", "requester")

    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    request_id = create_resp.json()["id"]

    resp = await client.delete(
        f"/api/pickup-requests/{request_id}",
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_create_pickup_request_with_custom_location(client: AsyncClient):
    """A requester can supply a custom_location, creating or reusing an Area."""
    req_token = await _register_login(client, "pr_req_custom@example.com", "requester")

    resp1 = await client.post(
        "/api/pickup-requests",
        json={"custom_location": "Clifton Block 4", "description": "Old monitor"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp1.status_code == 201
    area_id_1 = resp1.json()["area_id"]

    # Case-insensitive reuse of the same custom area
    resp2 = await client.post(
        "/api/pickup-requests",
        json={"custom_location": "clifton block 4", "description": "Keyboard"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp2.status_code == 201
    assert resp2.json()["area_id"] == area_id_1


@pytest.mark.asyncio
async def test_create_pickup_request_requires_location(client: AsyncClient):
    """Creating a pickup request without area_id or custom_location returns 422."""
    req_token = await _register_login(client, "pr_req_noloc@example.com", "requester")
    resp = await client.post(
        "/api/pickup-requests",
        json={"description": "Missing location"},
        headers={"Authorization": f"Bearer {req_token}"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_nested_party_details_and_privacy_rules(client: AsyncClient, db_session: AsyncSession):
    """Verify nested requester/collector/recycler info and server-side privacy rules."""
    _, admin_token = await create_user_direct(db_session, "pr_admin_priv@example.com", UserRole.ADMIN)
    area_id = await _create_area(client, admin_token, "Privacy Zone")

    req1_token = await _register_login(
        client,
        "req1_priv@example.com",
        "requester",
        full_name="Ayesha Requester",
        phone_number="+923001112233",
        address="House 7, Street 2",
        city="Karachi",
    )
    req2_token = await _register_login(client, "req2_priv@example.com", "requester")
    col1_token = await _register_login(
        client,
        "col1_priv@example.com",
        "collector",
        full_name="Bilal Collector",
        phone_number="+923214445566",
        vehicle_info="Suzuki Pickup LEA-4821",
    )
    col2_token = await _register_login(client, "col2_priv@example.com", "collector")
    rec_token = await _register_login(
        client,
        "rec_priv@example.com",
        "recycler",
        institute_name="GreenCycle Ltd",
        registration_number="EPA-PRIV-001",
    )

    # 1. Requester creates request -> sees own requester details, collector/recycler are None
    create_resp = await client.post(
        "/api/pickup-requests",
        json={"area_id": area_id, "description": "2 broken laptops"},
        headers={"Authorization": f"Bearer {req1_token}"},
    )
    assert create_resp.status_code == 201
    pr_data = create_resp.json()
    pr_id = pr_data["id"]
    assert pr_data["requester"]["full_name"] == "Ayesha Requester"
    assert pr_data["requester"]["phone_number"] == "+923001112233"
    assert pr_data["collector"] is None
    assert pr_data["recycler"] is None

    # Another requester cannot view req1's request (403)
    other_req_get = await client.get(
        f"/api/pickup-requests/{pr_id}",
        headers={"Authorization": f"Bearer {req2_token}"},
    )
    assert other_req_get.status_code == 403

    # Collector 1 sees pending requester phone/address
    pending_get = await client.get(
        f"/api/pickup-requests/{pr_id}",
        headers={"Authorization": f"Bearer {col1_token}"},
    )
    assert pending_get.status_code == 200
    assert pending_get.json()["requester"]["phone_number"] == "+923001112233"
    assert pending_get.json()["requester"]["address"] == "House 7, Street 2"

    # 2. Collector 1 accepts -> requester sees collector details; Collector 2 is denied (403)
    accept_resp = await client.patch(
        f"/api/pickup-requests/{pr_id}",
        json={"status": "accepted"},
        headers={"Authorization": f"Bearer {col1_token}"},
    )
    assert accept_resp.status_code == 200

    req_after_accept = await client.get(
        f"/api/pickup-requests/{pr_id}",
        headers={"Authorization": f"Bearer {req1_token}"},
    )
    assert req_after_accept.status_code == 200
    col_info = req_after_accept.json()["collector"]
    assert col_info["full_name"] == "Bilal Collector"
    assert col_info["phone_number"] == "+923214445566"
    assert col_info["vehicle_info"] == "Suzuki Pickup LEA-4821"
    assert col_info["role"] == "collector"

    col2_get = await client.get(
        f"/api/pickup-requests/{pr_id}",
        headers={"Authorization": f"Bearer {col2_token}"},
    )
    assert col2_get.status_code == 403

    # 3. Collector 1 lists recyclers and completes request with recycler_id
    rec_list_resp = await client.get("/api/recyclers", headers={"Authorization": f"Bearer {col1_token}"})
    assert rec_list_resp.status_code == 200
    rec_id = next(r["id"] for r in rec_list_resp.json() if r["registration_number"] == "EPA-PRIV-001")

    complete_resp = await client.patch(
        f"/api/pickup-requests/{pr_id}",
        json={"status": "completed", "recycler_id": rec_id},
        headers={"Authorization": f"Bearer {col1_token}"},
    )
    assert complete_resp.status_code == 200
    comp_data = complete_resp.json()
    assert comp_data["recycler"]["institute_name"] == "GreenCycle Ltd"
    assert comp_data["recycler"]["registration_number"] == "EPA-PRIV-001"

    # Recycler and Admin see all nested sections on GET /api/pickup-requests/{id}
    for tok in (rec_token, admin_token):
        view = await client.get(
            f"/api/pickup-requests/{pr_id}",
            headers={"Authorization": f"Bearer {tok}"},
        )
        assert view.status_code == 200
        body = view.json()
        assert body["requester"]["phone_number"] == "+923001112233"
        assert body["collector"]["full_name"] == "Bilal Collector"
        assert body["recycler"]["institute_name"] == "GreenCycle Ltd"
