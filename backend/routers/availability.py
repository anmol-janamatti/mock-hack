"""Doctor availability and roster search endpoints.

Owner: Agent 3 (`feature/availability-leaves`)
See API_CONTRACTS.md for full endpoint specifications.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/availability", tags=["Availability"])
