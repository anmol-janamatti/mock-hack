"""Dashboard, daily summary, and doctor utilization endpoints.

Owner: Agent 4 (`feature/appointments`)
See API_CONTRACTS.md for full endpoint specifications.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
