# app/schemas/admin.py
"""Pydantic schemas for the Admin Command Center endpoints."""

from pydantic import BaseModel
from app.schemas.pickup_requests import PickupRequestRead
from app.schemas.users import UserRead


class AdminSummary(BaseModel):
    total_users: int
    active_users: int
    requesters_count: int
    collectors_count: int
    recyclers_count: int
    admins_count: int
    total_areas: int
    total_requests: int
    pending_requests: int
    accepted_requests: int
    completed_requests: int
    cancelled_requests: int
    completion_rate: float


class AreaStats(BaseModel):
    id: int
    name: str
    description: str | None = None
    total_requests: int
    pending_requests: int
    accepted_requests: int
    completed_requests: int


class AdminOverviewResponse(BaseModel):
    summary: AdminSummary
    users: list[UserRead]
    areas: list[AreaStats]
    requests: list[PickupRequestRead]


class UserStatusUpdate(BaseModel):
    is_active: bool
