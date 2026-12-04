# app/routers/admin.py
"""Admin Command Center router: full-business visibility and user status control."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import get_current_user
from app.models.areas import Area
from app.models.pickup_requests import PickupRequest, RequestStatus
from app.models.users import User, UserRole
from app.routers.pickup_requests import _eager_options, _serialize_pickup_request
from app.schemas.admin import (
    AdminOverviewResponse,
    AdminSummary,
    AreaStats,
    UserStatusUpdate,
)
from app.schemas.users import UserRead

router = APIRouter()


def _require_admin(current_user: User) -> None:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )


@router.get("/overview", response_model=AdminOverviewResponse)
async def get_admin_overview(
    request_limit: int = Query(100, ge=1, le=200),
    user_limit: int = Query(100, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return full platform overview: KPIs, all users, area breakdown, and pickup requests."""
    _require_admin(current_user)

    users = (
        await db.execute(select(User).order_by(User.created_at.desc()).limit(user_limit))
    ).scalars().all()
    areas = (await db.execute(select(Area).order_by(Area.name.asc()))).scalars().all()
    requests = (
        await db.execute(
            select(PickupRequest)
            .options(*_eager_options())
            .order_by(PickupRequest.requested_at.desc())
            .limit(request_limit)
        )
    ).scalars().all()

    pending_count = sum(1 for r in requests if r.status == RequestStatus.PENDING)
    accepted_count = sum(1 for r in requests if r.status == RequestStatus.ACCEPTED)
    completed_count = sum(1 for r in requests if r.status == RequestStatus.COMPLETED)
    cancelled_count = sum(1 for r in requests if r.status == RequestStatus.CANCELLED)
    non_cancelled = len(requests) - cancelled_count
    completion_rate = round((completed_count / non_cancelled) * 100, 1) if non_cancelled > 0 else 0.0

    summary = AdminSummary(
        total_users=len(users),
        active_users=sum(1 for u in users if u.is_active),
        requesters_count=sum(1 for u in users if u.role == UserRole.REQUESTER),
        collectors_count=sum(1 for u in users if u.role == UserRole.COLLECTOR),
        recyclers_count=sum(1 for u in users if u.role == UserRole.RECYCLER),
        admins_count=sum(1 for u in users if u.role == UserRole.ADMIN),
        total_areas=len(areas),
        total_requests=len(requests),
        pending_requests=pending_count,
        accepted_requests=accepted_count,
        completed_requests=completed_count,
        cancelled_requests=cancelled_count,
        completion_rate=completion_rate,
    )

    area_stats = [
        AreaStats(
            id=a.id,
            name=a.name,
            description=a.description,
            total_requests=sum(1 for r in requests if r.area_id == a.id),
            pending_requests=sum(
                1 for r in requests if r.area_id == a.id and r.status == RequestStatus.PENDING
            ),
            accepted_requests=sum(
                1 for r in requests if r.area_id == a.id and r.status == RequestStatus.ACCEPTED
            ),
            completed_requests=sum(
                1 for r in requests if r.area_id == a.id and r.status == RequestStatus.COMPLETED
            ),
        )
        for a in areas
    ]

    serialized_requests = [_serialize_pickup_request(pr, current_user) for pr in requests]

    return AdminOverviewResponse(
        summary=summary,
        users=[UserRead.model_validate(u) for u in users],
        areas=area_stats,
        requests=serialized_requests,
    )


@router.patch("/users/{user_id}/status", response_model=UserRead)
async def update_user_status(
    user_id: int,
    body: UserStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Activate or deactivate a user account. Admin-only."""
    _require_admin(current_user)
    if user_id == current_user.id and not body.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own admin account",
        )
    target = await db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    target.is_active = body.is_active
    await db.commit()
    await db.refresh(target)
    return target
