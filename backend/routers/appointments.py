"""Appointment booking and lifecycle endpoints.

Owner: Agent 4 (`feature/appointments`)
See API_CONTRACTS.md for full endpoint specifications.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/appointments", tags=["Appointments"])
