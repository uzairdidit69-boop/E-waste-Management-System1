"""SQLAlchemy model for pickup requests.

A requester creates a request for waste collection in a specific area.
Status follows the workflow: pending -> accepted -> completed, or cancelled.
"""

import enum
from sqlalchemy import Column, DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship
from .base import Base


class RequestStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class PickupRequest(Base):
    __tablename__ = "pickup_requests"

    id = Column(Integer, primary_key=True, index=True)
    requester_id = Column(Integer, ForeignKey("requesters.id"), nullable=False, index=True)
    collector_id = Column(Integer, ForeignKey("collectors.id"), nullable=True, index=True)
    recycler_id = Column(Integer, ForeignKey("recyclers.id"), nullable=True, index=True)
    area_id = Column(Integer, ForeignKey("areas.id"), nullable=False, index=True)
    status = Column(
        SAEnum(RequestStatus, values_callable=lambda enum_cls: [e.value for e in enum_cls]),
        nullable=False,
        server_default="pending",
        index=True,
    )
    description = Column(Text, nullable=True)
    contact_phone = Column(String(20), nullable=True)
    requested_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    requester = relationship("Requester")
    collector = relationship("Collector")
    recycler = relationship("Recycler")

    def __repr__(self) -> str:
        return f"<PickupRequest id={self.id} status={self.status} requester_id={self.requester_id} collector_id={self.collector_id}>"
