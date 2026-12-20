"""Doctor roster, slot generation, and reusable availability validation service.

Owner: Agent 3 (`feature/availability-leaves`)

Shared contract required by Agent 4 (`booking_service.py`):
    def is_doctor_available(
        doctor_id: int,
        clinic_id: int,
        appointment_date: str,  # YYYY-MM-DD
        appointment_time: str,  # HH:MM (24-hour)
    ) -> tuple[bool, str | None]:
        '''Return (True, None) if available, else (False, reason).'''
"""
