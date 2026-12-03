# app/routers/recyclers.py
"""Recyclers router: authenticated listing of certified recyclers."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import get_db
from app.deps import get_current_user
from app.models.recyclers import Recycler
from app.models.users import User
from app.schemas.users import RecyclerInfo

router = APIRouter()


@router.get("", response_model=list[RecyclerInfo])
@router.get("/", response_model=list[RecyclerInfo], include_in_schema=False)
async def list_recyclers(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return registered recyclers with institute and registration details."""
    _ = current_user
    stmt = (
        select(Recycler)
        .join(Recycler.user)
        .options(selectinload(Recycler.user))
        .where(User.is_active.is_(True))
        .order_by(User.institute_name.asc().nulls_last(), Recycler.id.asc())
        .offset(offset)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [
        RecyclerInfo(
            id=rec.id,
            user_id=rec.user_id,
            institute_name=rec.user.institute_name if rec.user else None,
            registration_number=rec.user.registration_number if rec.user else None,
            institute_address=rec.user.institute_address if rec.user else None,
            contact_phone=rec.user.contact_phone if rec.user else None,
            accreditation_or_license_details=(
                rec.user.accreditation_or_license_details if rec.user else None
            ),
            description=rec.user.description if rec.user else None,
        )
        for rec in rows
    ]
