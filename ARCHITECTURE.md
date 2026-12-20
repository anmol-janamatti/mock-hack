# Architecture — Doctor Availability Scheduler Platform

## 1. Overview

Layered monolithic architecture using **React + Vite + Tailwind CSS + Axios** on the frontend and **FastAPI + Python `sqlite3` (raw parameterized SQL)** on the backend. No ORM (no SQLAlchemy/SQLModel), no Docker, no Redis, no Celery.

```text
React Frontend (Vite + Tailwind + Axios)
              |
              | HTTP / JSON
              v
FastAPI REST API (backend/main.py + routers/)
              |
              v
Business Logic Layer (backend/services/)
              |
              v
Shared SQLite Connection (backend/database.py)
              |
              v
Single SQLite Database (backend/data/database.db)
```

## 2. Database Schema Relationships

```text
DOCTORS 1 ---- M DOCTOR_CLINICS M ---- 1 CLINICS
   |                   |
   | 1:M               | 1:M (composite FK: doctor_id, clinic_id)
   v                   v
DOCTOR_LEAVES    DOCTOR_ROSTERS

PATIENTS 1 ---- M APPOINTMENTS M ---- 1 DOCTOR_CLINICS (doctor_id, location_id)
```

### Key Integrity Guarantees
- `PRAGMA foreign_keys = ON` enforced on every connection in `database.py`.
- Composite FK `(doctor_id, location_id)` -> `doctor_clinics(doctor_id, clinic_id)` prevents booking a doctor at a clinic they are not assigned to.
- Partial unique index `idx_appointments_doctor_slot_active` on `(doctor_id, appt_date, appt_time) WHERE status != 'CANCELLED'` prevents double-booking a doctor at **any** two clinics at the same time while allowing cancelled slots to be re-booked.
- `CHECK (start_date <= end_date)` on `doctor_leaves`.
- `CHECK (start_time < end_time)` on `doctor_rosters`.
- `CHECK (status IN ('BOOKED', 'COMPLETED', 'CANCELLED', 'NOSHOW'))` on `appointments`.

## 3. Data Ingestion Pipeline (Agent 2)

```text
CSV / Excel Files
       |
       v
Pandas Read & Normalization (dates, times, emails, duplicates)
       |
       v
Validation Rules
       |
       +----> Invalid Rows + Rejection Reasons (reported, not silently dropped)
       |
       v
Valid Rows -> SQLite (parameterized SQL inside transactions)
```

## 4. Module Ownership

| Branch | Owner | Files |
|---|---|---|
| `feature/backend-foundation` | Agent 1 | `main.py`, `database.py`, `schema.sql`, `services/validation_service.py`, `requirements.txt`, `tests/conftest.py`, docs |
| `feature/doctor-clinic` | Agent 2 | `routers/doctors.py`, `routers/clinics.py`, `services/data_ingestion.py`, `tests/test_doctors.py`, `tests/test_clinics.py` |
| `feature/availability-leaves` | Agent 3 | `routers/availability.py`, `services/availability_service.py`, `services/leave_service.py`, `tests/test_availability.py`, `tests/test_leaves.py` |
| `feature/appointments` | Agent 4 | `routers/appointments.py`, `routers/dashboard.py`, `services/booking_service.py`, `services/utilization_service.py`, `tests/test_appointments.py`, `tests/test_utilization.py` |
| `feature/frontend` | Agent 5 | `frontend/` |
