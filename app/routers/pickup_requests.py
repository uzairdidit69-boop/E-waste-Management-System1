# app/routers/pickup_requests.py
"""Pickup requests router: role-based CRUD, lifecycle, eager loading, and privacy."""

from datetime import datetime, UTC
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.deps import get_current_user
from app.models.areas import Area
from app.models.collectors import Collector
from app.models.pickup_requests import PickupRequest, RequestStatus
from app.models.recyclers import Recycler
from app.models.requesters import Requester
from app.models.users import User, UserRole
from app.schemas.pickup_requests import (
    PickupRequestCreate,
    PickupRequestRead,
    PickupRequestUpdate,
)
from app.schemas.users import CollectorInfo, RecyclerInfo, RequesterInfo

router = APIRouter()

VALID_TRANSITIONS = {
    RequestStatus.PENDING: {RequestStatus.ACCEPTED, RequestStatus.CANCELLED},
    RequestStatus.ACCEPTED: {RequestStatus.COMPLETED, RequestStatus.CANCELLED},
    RequestStatus.COMPLETED: set(),
    RequestStatus.CANCELLED: set(),
}


def _eager_options():
    return (
        selectinload(PickupRequest.requester).selectinload(Requester.user),
        selectinload(PickupRequest.collector).selectinload(Collector.user),
        selectinload(PickupRequest.recycler).selectinload(Recycler.user),
    )


async def _load_request(db: AsyncSession, request_id: int) -> PickupRequest | None:
    stmt = select(PickupRequest).options(*_eager_options()).where(PickupRequest.id == request_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def _get_requester(user: User, db: AsyncSession) -> Requester:
    """Helper: fetch the Requester profile for the given user or 403."""
    result = await db.execute(select(Requester).where(Requester.user_id == user.id))
    requester = result.scalar_one_or_none()
    if requester is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only requesters can perform this action",
        )
    return requester


async def _get_collector(user: User, db: AsyncSession) -> Collector:
    """Helper: fetch the Collector profile for the given user or 403."""
    result = await db.execute(select(Collector).where(Collector.user_id == user.id))
    collector = result.scalar_one_or_none()
    if collector is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only collectors can perform this action",
        )
    return collector


def _serialize_pickup_request(
    pr: PickupRequest,
    current_user: User,
    requester_profile: Requester | None = None,
    collector_profile: Collector | None = None,
) -> PickupRequestRead:
    """Build PickupRequestRead while enforcing server-side role privacy rules."""
    role = current_user.role
    is_own_request = requester_profile is not None and pr.requester_id == requester_profile.id
    collector_can_view_contact = (
        collector_profile is not None
        and (pr.status == RequestStatus.PENDING or pr.collector_id == collector_profile.id)
    )

    requester_info: RequesterInfo | None = None
    if pr.requester is not None:
        req_user = pr.requester.user
        show_contact = (
            role in (UserRole.ADMIN, UserRole.RECYCLER)
            or (role == UserRole.REQUESTER and is_own_request)
            or (role == UserRole.COLLECTOR and collector_can_view_contact)
        )
        effective_phone = (
            pr.contact_phone
            or (req_user.phone_number if req_user else None)
            or pr.requester.phone
        )
        effective_address = (req_user.address if req_user else None) or pr.requester.address
        requester_info = RequesterInfo(
            id=pr.requester.id,
            user_id=pr.requester.user_id,
            full_name=req_user.full_name if req_user else None,
            email=req_user.email if req_user else None,
            phone_number=effective_phone if show_contact else None,
            address=effective_address if show_contact else None,
            city=(req_user.city if req_user else None) if show_contact else None,
        )

    can_see_parties = (
        role in (UserRole.ADMIN, UserRole.RECYCLER, UserRole.COLLECTOR)
        or (role == UserRole.REQUESTER and is_own_request)
    )

    collector_info: CollectorInfo | None = None
    if can_see_parties and pr.collector is not None:
        col_user = pr.collector.user
        collector_info = CollectorInfo(
            id=pr.collector.id,
            user_id=pr.collector.user_id,
            full_name=col_user.full_name if col_user else None,
            role=col_user.role if col_user else UserRole.COLLECTOR,
            phone_number=col_user.phone_number if col_user else None,
            vehicle_info=col_user.vehicle_info if col_user else None,
            employee_or_license_number=(
                col_user.employee_or_license_number if col_user else None
            ),
        )

    recycler_info: RecyclerInfo | None = None
    if can_see_parties and pr.recycler is not None:
        rec_user = pr.recycler.user
        recycler_info = RecyclerInfo(
            id=pr.recycler.id,
            user_id=pr.recycler.user_id,
            institute_name=rec_user.institute_name if rec_user else None,
            registration_number=rec_user.registration_number if rec_user else None,
            institute_address=rec_user.institute_address if rec_user else None,
            contact_phone=rec_user.contact_phone if rec_user else None,
            accreditation_or_license_details=(
                rec_user.accreditation_or_license_details if rec_user else None
            ),
            description=rec_user.description if rec_user else None,
        )

    return PickupRequestRead(
        id=pr.id,
        requester_id=pr.requester_id,
        collector_id=pr.collector_id,
        recycler_id=pr.recycler_id,
        area_id=pr.area_id,
        status=pr.status,
        description=pr.description,
        contact_phone=pr.contact_phone if (
            role in (UserRole.ADMIN, UserRole.RECYCLER)
            or (role == UserRole.REQUESTER and is_own_request)
            or (role == UserRole.COLLECTOR and collector_can_view_contact)
        ) else None,
        requested_at=pr.requested_at,
        scheduled_at=pr.scheduled_at,
        completed_at=pr.completed_at,
        requester=requester_info,
        collector=collector_info,
        recycler=recycler_info,
    )


@router.get("", response_model=list[PickupRequestRead])
@router.get("/", response_model=list[PickupRequestRead], include_in_schema=False)
async def list_pickup_requests(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List pickup requests with eager-loaded party details and pagination."""
    stmt = select(PickupRequest).options(*_eager_options())
    requester_profile: Requester | None = None
    collector_profile: Collector | None = None

    if current_user.role == UserRole.REQUESTER:
        requester_profile = await _get_requester(current_user, db)
        stmt = stmt.where(PickupRequest.requester_id == requester_profile.id)
    elif current_user.role == UserRole.COLLECTOR:
        collector_profile = await _get_collector(current_user, db)
        stmt = stmt.where(
            or_(
                PickupRequest.status == RequestStatus.PENDING,
                PickupRequest.collector_id == collector_profile.id,
            )
        )

    stmt = stmt.order_by(PickupRequest.requested_at.desc()).offset(offset).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [
        _serialize_pickup_request(pr, current_user, requester_profile, collector_profile)
        for pr in rows
    ]


@router.get("/{request_id}", response_model=PickupRequestRead)
async def get_pickup_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single pickup request with role-based authorization and privacy."""
    pr = await _load_request(db, request_id)
    if pr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    requester_profile: Requester | None = None
    collector_profile: Collector | None = None
    if current_user.role == UserRole.REQUESTER:
        requester_profile = await _get_requester(current_user, db)
        if pr.requester_id != requester_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    elif current_user.role == UserRole.COLLECTOR:
        collector_profile = await _get_collector(current_user, db)
        if pr.status != RequestStatus.PENDING and pr.collector_id != collector_profile.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return _serialize_pickup_request(pr, current_user, requester_profile, collector_profile)


@router.post("", response_model=PickupRequestRead, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=PickupRequestRead, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_pickup_request(
    body: PickupRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new pickup request. Requester role required."""
    requester = await _get_requester(current_user, db)

    resolved_area_id = body.area_id
    if body.custom_location:
        existing_area = (
            await db.execute(
                select(Area).where(func.lower(Area.name) == body.custom_location.lower())
            )
        ).scalar_one_or_none()
        if existing_area is not None:
            resolved_area_id = existing_area.id
        else:
            new_area = Area(
                name=body.custom_location,
                description="User-added service location",
            )
            db.add(new_area)
            await db.flush()
            resolved_area_id = new_area.id

    pr = PickupRequest(
        requester_id=requester.id,
        area_id=resolved_area_id,
        description=body.description,
        contact_phone=body.contact_phone or current_user.phone_number or requester.phone,
        scheduled_at=body.scheduled_at,
        status=RequestStatus.PENDING,
    )
    db.add(pr)
    await db.commit()
    loaded = await _load_request(db, pr.id)
    assert loaded is not None
    return _serialize_pickup_request(loaded, current_user, requester_profile=requester)


@router.patch("/{request_id}", response_model=PickupRequestRead)
async def update_pickup_request(
    request_id: int,
    body: PickupRequestUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a pickup request status, recycler assignment, or schedule."""
    pr = await db.get(PickupRequest, request_id)
    if pr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    requester_profile: Requester | None = None
    collector_profile: Collector | None = None

    if body.recycler_id is not None:
        if current_user.role not in (UserRole.COLLECTOR, UserRole.ADMIN):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only collectors or admins can assign a recycler",
            )
        recycler = await db.get(Recycler, body.recycler_id)
        if recycler is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recycler not found",
            )

    target_status = body.status
    if target_status is not None and target_status != pr.status:
        allowed_transitions = VALID_TRANSITIONS.get(pr.status, set())
        if target_status not in allowed_transitions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot transition status from '{pr.status.value}' to '{target_status.value}'",
            )

        if current_user.role == UserRole.REQUESTER:
            requester_profile = await _get_requester(current_user, db)
            if pr.requester_id != requester_profile.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
            if target_status != RequestStatus.CANCELLED:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Requesters can only cancel their own requests",
                )
        elif current_user.role == UserRole.COLLECTOR:
            collector_profile = await _get_collector(current_user, db)
            if target_status == RequestStatus.ACCEPTED:
                if pr.status != RequestStatus.PENDING:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Only pending requests can be accepted",
                    )
                pr.collector_id = collector_profile.id
            elif target_status == RequestStatus.COMPLETED:
                if pr.collector_id != collector_profile.id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="You can only complete requests assigned to you",
                    )
                pr.completed_at = datetime.now(UTC)
            elif target_status == RequestStatus.CANCELLED:
                if pr.collector_id != collector_profile.id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="You can only cancel requests assigned to you",
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Collector not authorized for this status change",
                )
        elif current_user.role == UserRole.RECYCLER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Recyclers have read-only access",
            )
        elif current_user.role == UserRole.ADMIN:
            if target_status == RequestStatus.COMPLETED:
                pr.completed_at = datetime.now(UTC)

        pr.status = target_status

    update_data = body.model_dump(exclude_unset=True, exclude={"status"})
    for field, value in update_data.items():
        setattr(pr, field, value)

    await db.commit()
    loaded = await _load_request(db, pr.id)
    assert loaded is not None
    return _serialize_pickup_request(loaded, current_user, requester_profile, collector_profile)


@router.delete("/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pickup_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Hard-delete a pickup request. Admin-only."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    pr = await db.get(PickupRequest, request_id)
    if pr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    await db.delete(pr)
    await db.commit()
