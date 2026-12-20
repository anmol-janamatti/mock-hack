-- Doctor Availability Scheduler Platform - Shared SQLite Schema
-- Strict rules: Python built-in sqlite3 + raw SQL (no ORM).
-- Note: Update column mappings if external CSV/Excel dataset files are supplied.

PRAGMA foreign_keys = ON;

-- 1. Doctors
CREATE TABLE IF NOT EXISTS doctors (
    doctor_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    speciality TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT,
    qualification TEXT,
    experience_years INTEGER CHECK (experience_years IS NULL OR experience_years >= 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 2. Clinics (locations)
CREATE TABLE IF NOT EXISTS clinics (
    clinic_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    address TEXT,
    city TEXT,
    phone TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 3. Patients
CREATE TABLE IF NOT EXISTS patients (
    patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT,
    date_of_birth TEXT,
    gender TEXT CHECK (gender IS NULL OR gender IN ('Male', 'Female', 'Other')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- 4. Doctor-Clinic Junction Table (Many-to-Many)
CREATE TABLE IF NOT EXISTS doctor_clinics (
    doctor_id INTEGER NOT NULL,
    clinic_id INTEGER NOT NULL,
    is_primary INTEGER NOT NULL DEFAULT 0 CHECK (is_primary IN (0, 1)),
    assigned_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (doctor_id, clinic_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    FOREIGN KEY (clinic_id) REFERENCES clinics(clinic_id) ON DELETE CASCADE
);

-- 5. Doctor Rosters (Weekly recurring availability at a specific clinic)
-- Times stored in 24-hour HH:MM format (e.g., '09:00', '17:00')
CREATE TABLE IF NOT EXISTS doctor_rosters (
    roster_id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL,
    clinic_id INTEGER NOT NULL,
    day_of_week TEXT NOT NULL CHECK (
        day_of_week IN ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
    ),
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    slot_duration_minutes INTEGER NOT NULL DEFAULT 15 CHECK (slot_duration_minutes = 15),
    CHECK (start_time < end_time),
    UNIQUE (doctor_id, clinic_id, day_of_week, start_time, end_time),
    FOREIGN KEY (doctor_id, clinic_id) REFERENCES doctor_clinics(doctor_id, clinic_id) ON DELETE CASCADE
);

-- 6. Doctor Leaves
-- Dates stored in ISO format YYYY-MM-DD
CREATE TABLE IF NOT EXISTS doctor_leaves (
    leave_id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (start_date <= end_date),
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE CASCADE
);

-- 7. Appointments
-- location_id references clinics(clinic_id)
-- appt_date stored as YYYY-MM-DD, appt_time stored as HH:MM (24-hour, 15-min aligned)
CREATE TABLE IF NOT EXISTS appointments (
    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NOT NULL,
    location_id INTEGER NOT NULL,
    appt_date TEXT NOT NULL,
    appt_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'BOOKED' CHECK (
        status IN ('BOOKED', 'COMPLETED', 'CANCELLED', 'NOSHOW')
    ),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (patient_id) REFERENCES patients(patient_id) ON DELETE RESTRICT,
    FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id) ON DELETE RESTRICT,
    FOREIGN KEY (location_id) REFERENCES clinics(clinic_id) ON DELETE RESTRICT,
    FOREIGN KEY (doctor_id, location_id) REFERENCES doctor_clinics(doctor_id, clinic_id) ON DELETE RESTRICT
);

-- Indexes for common query patterns
CREATE INDEX IF NOT EXISTS idx_doctors_speciality ON doctors(speciality);
CREATE INDEX IF NOT EXISTS idx_doctors_name ON doctors(name);
CREATE INDEX IF NOT EXISTS idx_doctor_clinics_clinic ON doctor_clinics(clinic_id);
CREATE INDEX IF NOT EXISTS idx_rosters_doctor_day ON doctor_rosters(doctor_id, day_of_week);
CREATE INDEX IF NOT EXISTS idx_rosters_clinic_day ON doctor_rosters(clinic_id, day_of_week);
CREATE INDEX IF NOT EXISTS idx_leaves_doctor_dates ON doctor_leaves(doctor_id, start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments(patient_id);
CREATE INDEX IF NOT EXISTS idx_appointments_date_status ON appointments(appt_date, status);
CREATE INDEX IF NOT EXISTS idx_appointments_location_date ON appointments(location_id, appt_date);

-- Prevent double-booking a doctor at the same date & time across ANY clinic
-- Cancelled appointments do not block re-booking of that slot.
CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_doctor_slot_active
ON appointments (doctor_id, appt_date, appt_time)
WHERE status != 'CANCELLED';
