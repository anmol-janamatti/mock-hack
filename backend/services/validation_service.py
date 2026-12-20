"""Shared validation helpers for dates, times, emails, and 15-minute slots.

Owner: Agent 1 (`feature/backend-foundation`)
Reusable by Agents 2, 3, and 4.
"""

from datetime import date, datetime, time
import re

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
VALID_DAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
VALID_APPOINTMENT_STATUSES = ("BOOKED", "COMPLETED", "CANCELLED", "NOSHOW")
VALID_STATUS_TRANSITIONS = {
    "BOOKED": {"COMPLETED", "CANCELLED", "NOSHOW"},
    "COMPLETED": set(),
    "CANCELLED": set(),
    "NOSHOW": set(),
}


def is_valid_email(email: str) -> bool:
    """Validate basic email syntax."""
    return bool(EMAIL_REGEX.match(email.strip()))


def parse_iso_date(value: str) -> date:
    """Parse YYYY-MM-DD date string or raise ValueError."""
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def parse_time_hhmm(value: str) -> time:
    """Parse 24-hour HH:MM time string or raise ValueError."""
    return datetime.strptime(value.strip(), "%H:%M").time()


def is_15_min_aligned(value: str | time) -> bool:
    """Return True if time is aligned to a 15-minute boundary (00, 15, 30, 45)."""
    parsed = parse_time_hhmm(value) if isinstance(value, str) else value
    return parsed.minute % 15 == 0 and parsed.second == 0


def weekday_name(target_date: date | str) -> str:
    """Return full English weekday name (e.g., 'Monday') for a date."""
    parsed = parse_iso_date(target_date) if isinstance(target_date, str) else target_date
    return parsed.strftime("%A")
