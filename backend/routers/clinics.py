"""Clinic management endpoints.

Owner: Agent 2 (`feature/doctor-clinic`)
See API_CONTRACTS.md for full endpoint specifications.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/clinics", tags=["Clinics"])
