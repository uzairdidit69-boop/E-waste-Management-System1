"""SQLAlchemy model for users of the E‑waste platform.

Roles are defined as an Enum matching the specification (requester, collector, recycler, admin).
Password is stored as a hashed string (argon2). Email is stored lower‑cased and unique.
"""

import enum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum as SAEnum, ForeignKey, Text, func
from .base import Base

class UserRole(str, enum.Enum):
    REQUESTER = "requester"
    COLLECTOR = "collector"
    RECYCLER = "recycler"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(
        SAEnum(UserRole, values_callable=lambda enum_cls: [e.value for e in enum_cls]),
        nullable=False,
        default=UserRole.REQUESTER,
    )
    is_active = Column(Boolean, nullable=False, default=True)
    area_id = Column(Integer, ForeignKey("areas.id"), nullable=True)

    # Requester & Collector shared identity / contact fields
    full_name = Column(String(150), nullable=True)
    phone_number = Column(String(20), nullable=True)
    address = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)

    # Collector-specific fields
    vehicle_info = Column(String(150), nullable=True)
    employee_or_license_number = Column(String(100), nullable=True)

    # Recycler-specific fields
    institute_name = Column(String(200), nullable=True)
    registration_number = Column(String(100), nullable=True, unique=True, index=True)
    institute_address = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    accreditation_or_license_details = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"
