"""Appointment booking and status lifecycle service.

Owner: Agent 4 (`feature/appointments`)
Must call `services.availability_service.is_doctor_available(...)` and use
`BEGIN IMMEDIATE` transactions with parameterized SQL to prevent double booking.
"""
