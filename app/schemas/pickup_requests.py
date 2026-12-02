# app/schemas/pickup_requests.py
"""Pydantic schemas for pickup requests."""

from datetime import datetime
from pydantic import BaseModel, Field, model_validator
from app.models.pickup_requests import RequestStatus


class PickupRequestCreate(BaseModel):
    area_id: int | None = None
    custom_location: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    scheduled_at: datetime | None = None

    @model_validator(mode="after")
    def validate_location(self) -> "PickupRequestCreate":
        if self.custom_location is not None:
            self.custom_location = self.custom_location.strip()
        if not self.area_id and not self.custom_location:
            raise ValueError("Either area_id or custom_location must be provided")
        return self


class PickupRequestUpdate(BaseModel):
    status: RequestStatus | None = None
    scheduled_at: datetime | None = None
    completed_at: datetime | None = None
    description: str | None = None


class PickupRequestRead(BaseModel):
    id: int
    requester_id: int
    collector_id: int | None = None
    area_id: int
    status: RequestStatus
    description: str | None
    requested_at: datetime
    scheduled_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}
