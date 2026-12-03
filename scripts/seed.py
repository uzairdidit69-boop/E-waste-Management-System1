# scripts/seed.py
"""Seed demo users, service areas, and pickup requests for local development."""

import asyncio
from datetime import datetime, timezone
import os
from pathlib import Path
import sys

from dotenv import load_dotenv

# Ensure root in sys.path
BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

load_dotenv(BASE_DIR / ".env")

from sqlalchemy import select, delete
from app.config import settings
from app.db import get_session_local
from app.auth import hash_password
from app.models.users import User, UserRole
from app.models.requesters import Requester
from app.models.collectors import Collector
from app.models.recyclers import Recycler
from app.models.areas import Area
from app.models.pickup_requests import PickupRequest, RequestStatus

# Refuse to run in production
if settings.is_production or os.getenv("ENV", "").lower() in ("production", "prod") or os.getenv("ENVIRONMENT", "").lower() in ("production", "prod"):
    print("[!] ERROR: seed.py cannot be executed in production environment!")
    sys.exit(1)

USERS_DATA = [
    {
        "email": "admin@ecotrack.com",
        "password": "Admin123!",
        "role": UserRole.ADMIN,
        "full_name": "EcoTrack Platform Admin",
        "phone_number": "+923000000001",
    },
    {
        "email": "requester@ecotrack.com",
        "password": "Requester123!",
        "role": UserRole.REQUESTER,
        "full_name": "Ayesha Siddiqui",
        "phone_number": "+923001234567",
        "address": "123 Eco Way, Block 4",
        "city": "Karachi",
    },
    {
        "email": "collector@ecotrack.com",
        "password": "Collector123!",
        "role": UserRole.COLLECTOR,
        "full_name": "Bilal Ahmed",
        "phone_number": "+923219876543",
        "vehicle_info": "White Suzuki Pickup (LEA-4821)",
        "employee_or_license_number": "COL-2026-091",
    },
    {
        "email": "recycler@ecotrack.com",
        "password": "Recycler123!",
        "role": UserRole.RECYCLER,
        "institute_name": "GreenCycle Processing Ltd.",
        "registration_number": "EPA-REC-2026-001",
        "institute_address": "Plot 14, Korangi Industrial Estate",
        "contact_phone": "+922135550199",
        "accreditation_or_license_details": "ISO 14001 & R2v3 Certified",
        "description": "Certified electronics dismantling, battery recovery, and PCB refining facility.",
    },
]

AREAS_DATA = [
    {
        "name": "Downtown District",
        "description": "Central commercial & corporate offices zone",
    },
    {
        "name": "Green Valley",
        "description": "Residential neighborhoods and education center",
    },
    {
        "name": "Tech Innovation Hub",
        "description": "Hardware testing labs, startups, and IT center",
    },
]


async def seed():
    SessionLocal = get_session_local()
    assert SessionLocal is not None, "DATABASE_URL must be configured to run seed.py"
    async with SessionLocal() as session:
        # Clean up legacy .local dummy entries
        await session.execute(delete(User).where(User.email.like("%@ecotrack.local")))
        await session.flush()

        created_users = {}
        for u in USERS_DATA:
            res = await session.execute(select(User).where(User.email == u["email"]))
            user = res.scalar_one_or_none()
            if not user:
                user = User(
                    email=u["email"],
                    hashed_password=hash_password(u["password"]),
                    role=u["role"],
                    is_active=True,
                    full_name=u.get("full_name"),
                    phone_number=u.get("phone_number"),
                    address=u.get("address"),
                    city=u.get("city"),
                    vehicle_info=u.get("vehicle_info"),
                    employee_or_license_number=u.get("employee_or_license_number"),
                    institute_name=u.get("institute_name"),
                    registration_number=u.get("registration_number"),
                    institute_address=u.get("institute_address"),
                    contact_phone=u.get("contact_phone"),
                    accreditation_or_license_details=u.get("accreditation_or_license_details"),
                    description=u.get("description"),
                )
                session.add(user)
                await session.flush()

                # Add specific profile
                if user.role == UserRole.REQUESTER:
                    session.add(
                        Requester(
                            user_id=user.id,
                            phone=u.get("phone_number"),
                            address=u.get("address"),
                        )
                    )
                elif user.role == UserRole.COLLECTOR:
                    session.add(Collector(user_id=user.id))
                elif user.role == UserRole.RECYCLER:
                    session.add(Recycler(user_id=user.id))
                print(f"[+] Created user: {u['email']} ({u['role'].value})")
            else:
                print(f"[-] User {u['email']} already exists")
            created_users[u["role"]] = user

        # Seed areas
        created_areas = []
        for a in AREAS_DATA:
            res = await session.execute(select(Area).where(Area.name == a["name"]))
            area = res.scalar_one_or_none()
            if not area:
                area = Area(name=a["name"], description=a["description"])
                session.add(area)
                await session.flush()
                print(f"[+] Created area: {a['name']}")
            else:
                print(f"[-] Area {a['name']} already exists")
            created_areas.append(area)

        # Seed sample requests
        requester = created_users.get(UserRole.REQUESTER)
        collector = created_users.get(UserRole.COLLECTOR)
        recycler = created_users.get(UserRole.RECYCLER)
        if requester and created_areas:
            res_req = await session.execute(
                select(Requester).where(Requester.user_id == requester.id)
            )
            req_profile = res_req.scalar_one_or_none()

            col_profile = None
            if collector:
                res_col = await session.execute(
                    select(Collector).where(Collector.user_id == collector.id)
                )
                col_profile = res_col.scalar_one_or_none()

            rec_profile = None
            if recycler:
                res_rec = await session.execute(
                    select(Recycler).where(Recycler.user_id == recycler.id)
                )
                rec_profile = res_rec.scalar_one_or_none()

            if req_profile:
                res_pr = await session.execute(
                    select(PickupRequest).where(PickupRequest.requester_id == req_profile.id)
                )
                existing_requests = res_pr.scalars().all()
                if not existing_requests:
                    sample_requests = [
                        PickupRequest(
                            requester_id=req_profile.id,
                            area_id=created_areas[0].id,
                            status=RequestStatus.PENDING,
                            contact_phone=requester.phone_number,
                            description="2 old desktop towers, 1 CRT monitor, 4 keyboards",
                            requested_at=datetime.now(timezone.utc),
                        ),
                        PickupRequest(
                            requester_id=req_profile.id,
                            collector_id=col_profile.id if col_profile else None,
                            area_id=created_areas[1].id,
                            status=RequestStatus.ACCEPTED,
                            contact_phone=requester.phone_number,
                            description="15 decommissioned lithium-ion laptop batteries",
                            requested_at=datetime.now(timezone.utc),
                        ),
                        PickupRequest(
                            requester_id=req_profile.id,
                            collector_id=col_profile.id if col_profile else None,
                            recycler_id=rec_profile.id if rec_profile else None,
                            area_id=created_areas[2].id,
                            status=RequestStatus.COMPLETED,
                            contact_phone=requester.phone_number,
                            description="Server rack switches and cables batch",
                            requested_at=datetime.now(timezone.utc),
                            completed_at=datetime.now(timezone.utc),
                        ),
                    ]
                    session.add_all(sample_requests)
                    print(f"[+] Created {len(sample_requests)} sample pickup requests")

        await session.commit()
        print("\nSeed completed successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
