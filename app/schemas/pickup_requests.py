# app/schemas/pickup_requests.py
"""Pydantic schemas for pickup requests with nested party details."""

from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator
from app.models.pickup_requests import RequestStatus
from app.schemas.users import (
    CollectorInfo,
    RecyclerInfo,
    RequesterInfo,
    validate_phone_format,
)


class PickupRequestCreate(BaseModel):
    area_id: int | None = None
    custom_location: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    contact_phone: str | None = None
    scheduled_at: datetime | None = None

    @field_validator("contact_phone")
    @classmethod
    def check_contact_phone(cls, v: str | None) -> str | None:
        return validate_phone_format(v)

    @model_validator(mode="after")
    def validate_location(self) -> "PickupRequestCreate":
        if self.custom_location is not None:
            self.custom_location = self.custom_location.strip()
        if not self.area_id and not self.custom_location:
            raise ValueError("Either area_id or custom_location must be provided")
        return self


class PickupRequestUpdate(BaseModel):
    status: RequestStatus | None = None
    recycler_id: int | None = None
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    description: str | None = None


class PickupRequestRead(BaseModel):
    id: int
    requester_id: int
    collector_id: int | None = None
    recycler_id: int | None = None
    area_id: int
    status: RequestStatus
    description: str | None = None
    contact_phone: str | None = None
    requested_at: datetime
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    requester: RequesterInfo | None = None
    collector: CollectorInfo | None = None
    recycler: RecyclerInfo | None = None

    model_config = {"from_attributes": True}
