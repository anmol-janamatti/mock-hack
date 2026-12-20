# API Contracts — Doctor Availability Scheduler Platform

Base URL (local development): `http://localhost:8000`
Interactive Swagger UI: `http://localhost:8000/docs`

> **Shared Rules**
> - All dates use ISO format `YYYY-MM-DD` (e.g., `2026-12-21`).
> - All times use 24-hour `HH:MM` format (e.g., `09:00`, `14:30`).
> - Appointment slots are strictly **15-minute intervals** (`:00`, `:15`, `:30`, `:45`).
> - Standard error format: `{"detail": "<human-readable error message>"}` with appropriate HTTP status code (`400`, `404`, `409`, `422`, `500`).
> - Appointment `location_id` maps directly to `clinics.clinic_id`.
> - Status lifecycle: `BOOKED` -> `COMPLETED` | `CANCELLED` | `NOSHOW`.

---

## 1. Health Check (Agent 1)

### `GET /health`
- **Response `200 OK`:**
```json
{
  "status": "healthy",
  "database": "connected"
}
```

---

## 2. Doctors (Agent 2)

### `GET /doctors`
List or search doctors.
- **Query Params (optional):**
  - `name` (`string`): Case-insensitive partial match on doctor name.
  - `speciality` (`string`): Case-insensitive partial/exact match on speciality.
  - `clinic_id` (`integer`): Filter doctors working at a specific clinic.
- **Response `200 OK`:**
```json
[
  {
    "doctor_id": 1,
    "name": "Dr. Asha Rao",
    "speciality": "Pediatrics",
    "email": "asha.rao@clinic.org",
    "phone": "9876543210",
    "qualification": "MD Pediatrics",
    "experience_years": 10,
    "clinics": [
      { "clinic_id": 1, "name": "Central City Clinic", "is_primary": 1 }
    ]
  }
]
```

### `GET /doctors/{doctor_id}`
Get full details for a single doctor including associated clinics.
- **Response `200 OK`:** Single doctor object (same shape as above).
- **Errors:** `404 Not Found` if doctor does not exist.

### `POST /admin/doctors`
Create a doctor and optionally associate with one or more clinics in a single transaction.
- **Request Body:**
```json
{
  "name": "Dr. Meera Nair",
  "speciality": "Gynecology",
  "email": "meera.nair@clinic.org",
  "phone": "9876500001",
  "qualification": "MS OBG",
  "experience_years": 8,
  "clinic_ids": [1, 2]
}
```
- **Response `201 Created`:** Created doctor object with `clinics`.
- **Errors:** `400 Bad Request` (invalid email/clinic reference), `409 Conflict` (duplicate email).

### `PUT /admin/doctors/{doctor_id}`
Update doctor details.
- **Request Body:** Any subset of `name`, `speciality`, `email`, `phone`, `qualification`, `experience_years`.
- **Response `200 OK`:** Updated doctor object.
- **Errors:** `404 Not Found`, `409 Conflict`.

### `POST /admin/doctors/{doctor_id}/clinics`
Associate an existing doctor with an existing clinic.
- **Request Body:**
```json
{
  "clinic_id": 2,
  "is_primary": 0
}
```
- **Response `201 Created`:**
```json
{ "doctor_id": 1, "clinic_id": 2, "is_primary": 0 }
```
- **Errors:** `404 Not Found`, `409 Conflict` (association already exists).

---

## 3. Clinics (Agent 2)

### `GET /clinics`
- **Response `200 OK`:**
```json
[
  {
    "clinic_id": 1,
    "name": "Central City Clinic",
    "address": "12 MG Road",
    "city": "Bengaluru",
    "phone": "080-12345678"
  }
]
```

### `GET /clinics/{clinic_id}`
Get clinic details including its doctors.
- **Response `200 OK`:**
```json
{
  "clinic_id": 1,
  "name": "Central City Clinic",
  "address": "12 MG Road",
  "city": "Bengaluru",
  "phone": "080-12345678",
  "doctors": [
    { "doctor_id": 1, "name": "Dr. Asha Rao", "speciality": "Pediatrics" }
  ]
}
```
- **Errors:** `404 Not Found`.

### `POST /admin/clinics`
- **Request Body:**
```json
{
  "name": "North Care Clinic",
  "address": "44 Park Ave",
  "city": "Bengaluru",
  "phone": "080-22223333"
}
```
- **Response `201 Created`:** Created clinic object.
- **Errors:** `409 Conflict` (duplicate clinic name).

---

## 4. Availability, Rosters & Leaves (Agent 3)

### `GET /availability`
Get available 15-minute slots for a specific doctor and clinic on a given date.
- **Query Params (required):**
  - `doctor_id` (`integer`)
  - `date` (`string`, `YYYY-MM-DD`)
- **Query Params (optional):**
  - `clinic_id` (`integer`)
- **Response `200 OK`:**
```json
{
  "doctor_id": 1,
  "doctor_name": "Dr. Asha Rao",
  "speciality": "Pediatrics",
  "date": "2026-12-21",
  "day_of_week": "Monday",
  "on_leave": false,
  "clinics": [
    {
      "clinic_id": 1,
      "clinic_name": "Central City Clinic",
      "start_time": "09:00",
      "end_time": "12:00",
      "available_slots": ["09:00", "09:15", "09:30", "10:00"]
    }
  ]
}
```
- **Errors:** `400 Bad Request` (invalid date format), `404 Not Found` (doctor not found).

### `GET /availability/search`
Search available doctors & slots (supports Pediatric date search and General Physician preferred time range search).
- **Query Params (optional):**
  - `name` (`string`)
  - `speciality` (`string`)
  - `clinic_id` (`integer`)
  - `date` (`string`, `YYYY-MM-DD`)
  - `start_time` (`string`, `HH:MM`)
  - `end_time` (`string`, `HH:MM`)
- **Response `200 OK`:**
```json
[
  {
    "doctor_id": 1,
    "doctor_name": "Dr. Asha Rao",
    "speciality": "Pediatrics",
    "clinic_id": 1,
    "clinic_name": "Central City Clinic",
    "date": "2026-12-21",
    "day_of_week": "Monday",
    "available_slots": ["10:00", "10:15", "10:30"]
  }
]
```

### `POST /admin/rosters`
Create a weekly roster entry for a doctor at a clinic.
- **Request Body:**
```json
{
  "doctor_id": 1,
  "clinic_id": 1,
  "day_of_week": "Monday",
  "start_time": "09:00",
  "end_time": "13:00"
}
```
- **Response `201 Created`:** Created roster object with `roster_id`.
- **Errors:** `400 Bad Request` (invalid time/day or doctor not linked to clinic), `409 Conflict` (duplicate roster).

### `GET /admin/leaves`
List doctor leaves (optional query param `doctor_id`).
- **Response `200 OK`:**
```json
[
  {
    "leave_id": 1,
    "doctor_id": 1,
    "doctor_name": "Dr. Asha Rao",
    "start_date": "2026-12-24",
    "end_date": "2026-12-26",
    "reason": "Conference"
  }
]
```

### `POST /admin/leaves`
Record a doctor leave (`start_date <= end_date`).
- **Request Body:**
```json
{
  "doctor_id": 1,
  "start_date": "2026-12-24",
  "end_date": "2026-12-26",
  "reason": "Conference"
}
```
- **Response `201 Created`:** Created leave object with `leave_id`.
- **Errors:** `400 Bad Request` (`start_date > end_date` or invalid date), `404 Not Found` (doctor not found).

### Shared Internal Python Contract (Agent 3 -> Agent 4)
In `backend/services/availability_service.py`:
```python
def is_doctor_available(
    doctor_id: int,
    clinic_id: int,
    appointment_date: str,  # YYYY-MM-DD
    appointment_time: str,  # HH:MM
) -> tuple[bool, str | None]:
    """Return (True, None) if valid and available, else (False, reason)."""
```
Verifies: doctor exists, doctor-clinic link exists, roster exists for weekday, slot within roster bounds (slot + 15 min <= end_time), doctor not on leave, slot aligned to 15-minute interval.

---

## 5. Appointments & Lifecycle (Agent 4)

### `POST /appointments`
Book a new appointment (initial status `BOOKED`). Uses `BEGIN IMMEDIATE` transaction.
- **Request Body:**
```json
{
  "patient_id": 1,
  "doctor_id": 1,
  "location_id": 1,
  "appt_date": "2026-12-21",
  "appt_time": "10:00",
  "notes": "Routine checkup"
}
```
- **Response `201 Created`:**
```json
{
  "appointment_id": 101,
  "patient_id": 1,
  "doctor_id": 1,
  "location_id": 1,
  "appt_date": "2026-12-21",
  "appt_time": "10:00",
  "status": "BOOKED",
  "notes": "Routine checkup"
}
```
- **Errors:**
  - `400 Bad Request` (past date/time, not 15-min aligned, doctor on leave, outside roster)
  - `404 Not Found` (patient, doctor, or clinic not found)
  - `409 Conflict` (slot already booked for this doctor at any clinic)

### `GET /appointments`
List appointments (optional filters: `patient_id`, `doctor_id`, `location_id`, `appt_date`, `status`).
- **Response `200 OK`:** Array of appointment objects (enriched with `patient_name`, `doctor_name`, `clinic_name` when available).

### `GET /appointments/{appointment_id}`
Retrieve a single appointment by ID.
- **Response `200 OK`:** Single appointment object.
- **Errors:** `404 Not Found`.

### `PATCH /appointments/{appointment_id}/status`
Transition appointment status. Allowed transitions:
- `BOOKED` -> `COMPLETED`
- `BOOKED` -> `CANCELLED`
- `BOOKED` -> `NOSHOW`
- **Request Body:**
```json
{ "status": "COMPLETED" }
```
- **Response `200 OK`:** Updated appointment object.
- **Errors:** `400 Bad Request` (invalid status or disallowed transition), `404 Not Found`.

---

## 6. Dashboard & Utilization (Agent 4)

### `GET /dashboard/summary`
Daily appointment summary.
- **Query Params (optional):** `date` (`YYYY-MM-DD`, defaults to today).
- **Response `200 OK`:**
```json
{
  "date": "2026-12-21",
  "total_appointments": 12,
  "booked": 5,
  "completed": 4,
  "cancelled": 2,
  "noshow": 1
}
```

### `GET /dashboard/utilization`
Doctor utilization by clinic (`Utilization = (Booked Slots / Total Slots) * 100`).
Occupied/booked slots exclude `CANCELLED` appointments.
- **Query Params (optional):** `date` (`YYYY-MM-DD`), `clinic_id` (`integer`), `doctor_id` (`integer`).
- **Response `200 OK`:**
```json
[
  {
    "doctor_id": 1,
    "doctor_name": "Dr. Asha Rao",
    "speciality": "Pediatrics",
    "clinic_id": 1,
    "clinic_name": "Central City Clinic",
    "date": "2026-12-21",
    "total_slots": 16,
    "booked_slots": 6,
    "utilization_percent": 37.5
  }
]
```
