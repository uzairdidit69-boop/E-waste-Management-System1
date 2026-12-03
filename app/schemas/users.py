# app/schemas/users.py
"""Pydantic schemas for user registration, login, and role-safe responses."""

from datetime import datetime
import re
from pydantic import BaseModel, EmailStr, field_validator, model_validator
from app.models.users import UserRole

PHONE_RE = re.compile(r"^\+?\d{10,15}$")


def validate_phone_format(value: str | None) -> str | None:
    """Validate optional phone string: digits with optional leading +, 10-15 chars."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not PHONE_RE.match(cleaned):
        raise ValueError("Phone number must be 10-15 digits with an optional leading +")
    return cleaned


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: UserRole = UserRole.REQUESTER

    # Requester & Collector fields
    full_name: str | None = None
    phone_number: str | None = None
    address: str | None = None
    city: str | None = None

    # Collector optional fields
    vehicle_info: str | None = None
    employee_or_license_number: str | None = None

    # Recycler fields
    institute_name: str | None = None
    registration_number: str | None = None
    institute_address: str | None = None
    contact_phone: str | None = None
    accreditation_or_license_details: str | None = None
    description: str | None = None

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("role")
    @classmethod
    def disallow_admin_role(cls, v: UserRole) -> UserRole:
        if v == UserRole.ADMIN:
            raise ValueError("Registration as admin is not permitted")
        return v

    @field_validator("phone_number", "contact_phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        return validate_phone_format(v)

    @model_validator(mode="after")
    def validate_role_requirements(self) -> "UserCreate":
        for attr in (
            "full_name",
            "address",
            "city",
            "vehicle_info",
            "employee_or_license_number",
            "institute_name",
            "registration_number",
            "institute_address",
            "accreditation_or_license_details",
            "description",
        ):
            val = getattr(self, attr)
            if isinstance(val, str):
                stripped = val.strip()
                setattr(self, attr, stripped or None)

        if self.role == UserRole.REQUESTER:
            if not self.full_name:
                raise ValueError("full_name is required for requester registration")
            if not self.phone_number:
                raise ValueError("phone_number is required for requester registration")
            if not self.address:
                raise ValueError("address is required for requester registration")
            if not self.city:
                raise ValueError("city is required for requester registration")
        elif self.role == UserRole.COLLECTOR:
            if not self.full_name:
                raise ValueError("full_name is required for collector registration")
            if not self.phone_number:
                raise ValueError("phone_number is required for collector registration")
        elif self.role == UserRole.RECYCLER:
            if not self.institute_name:
                raise ValueError("institute_name is required for recycler registration")
            if not self.registration_number:
                raise ValueError("registration_number is required for recycler registration")
            if not self.institute_address:
                raise ValueError("institute_address is required for recycler registration")
            if not (self.contact_phone or self.phone_number):
                raise ValueError("contact_phone is required for recycler registration")
            if not self.contact_phone and self.phone_number:
                self.contact_phone = self.phone_number

        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    id: int
    email: str
    role: UserRole
    full_name: str | None = None

    model_config = {"from_attributes": True}


class RequesterInfo(BaseModel):
    id: int
    user_id: int
    full_name: str | None = None
    email: str | None = None
    phone_number: str | None = None
    address: str | None = None
    city: str | None = None


class CollectorInfo(BaseModel):
    id: int
    user_id: int
    full_name: str | None = None
    role: UserRole = UserRole.COLLECTOR
    phone_number: str | None = None
    vehicle_info: str | None = None
    employee_or_license_number: str | None = None


class RecyclerInfo(BaseModel):
    id: int
    user_id: int
    institute_name: str | None = None
    registration_number: str | None = None
    institute_address: str | None = None
    contact_phone: str | None = None
    accreditation_or_license_details: str | None = None
    description: str | None = None


class UserRead(BaseModel):
    id: int
    email: str
    role: UserRole
    is_active: bool
    full_name: str | None = None
    phone_number: str | None = None
    address: str | None = None
    city: str | None = None
    vehicle_info: str | None = None
    employee_or_license_number: str | None = None
    institute_name: str | None = None
    registration_number: str | None = None
    institute_address: str | None = None
    contact_phone: str | None = None
    accreditation_or_license_details: str | None = None
    description: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
