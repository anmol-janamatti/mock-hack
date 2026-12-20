"""Admin endpoints for managing doctors, clinics, rosters, leaves, and data ingestion.

Coordinators:
- Doctor/clinic admin routes: Agent 2 (`feature/doctor-clinic`)
- Leave/roster admin routes: Agent 3 (`feature/availability-leaves`)
- Integration review: Agent 1 (`feature/backend-foundation`)

See API_CONTRACTS.md for full endpoint specifications.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/admin", tags=["Admin"])
