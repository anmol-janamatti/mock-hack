"""Foundation smoke tests for schema constraints, health check, and OpenAPI docs."""

import sqlite3
import pytest


EXPECTED_TABLES = {
    "doctors",
    "clinics",
    "patients",
    "doctor_clinics",
    "doctor_rosters",
    "doctor_leaves",
    "appointments",
}


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}


def test_swagger_docs_available(client):
    response = client.get("/docs")
    assert response.status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"] == "Doctor Availability Scheduler Platform"


def test_schema_tables_created(db_conn):
    rows = db_conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    table_names = {row["name"] for row in rows}
    assert EXPECTED_TABLES.issubset(table_names)


def test_foreign_keys_enabled(db_conn):
    row = db_conn.execute("PRAGMA foreign_keys").fetchone()
    assert row[0] == 1


def test_double_booking_prevented_across_clinics(db_conn):
    db_conn.execute(
        "INSERT INTO doctors (name, speciality, email) VALUES (?, ?, ?)",
        ("Dr. Test", "Pediatrics", "dr.test@example.com"),
    )
    db_conn.execute("INSERT INTO clinics (name) VALUES (?)", ("Clinic A",))
    db_conn.execute("INSERT INTO clinics (name) VALUES (?)", ("Clinic B",))
    db_conn.execute("INSERT INTO patients (name, email) VALUES (?, ?)", ("Pat One", "p1@example.com"))
    db_conn.execute("INSERT INTO patients (name, email) VALUES (?, ?)", ("Pat Two", "p2@example.com"))
    db_conn.execute("INSERT INTO doctor_clinics (doctor_id, clinic_id) VALUES (1, 1)")
    db_conn.execute("INSERT INTO doctor_clinics (doctor_id, clinic_id) VALUES (1, 2)")
    db_conn.execute(
        """
        INSERT INTO appointments (patient_id, doctor_id, location_id, appt_date, appt_time, status)
        VALUES (1, 1, 1, '2026-12-21', '10:00', 'BOOKED')
        """
    )
    # Same doctor, same date & time, DIFFERENT clinic must fail
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            """
            INSERT INTO appointments (patient_id, doctor_id, location_id, appt_date, appt_time, status)
            VALUES (2, 1, 2, '2026-12-21', '10:00', 'BOOKED')
            """
        )


def test_cancelled_slot_can_be_rebooked(db_conn):
    db_conn.execute(
        "INSERT INTO doctors (name, speciality, email) VALUES (?, ?, ?)",
        ("Dr. Rebook", "General Medicine", "rebook@example.com"),
    )
    db_conn.execute("INSERT INTO clinics (name) VALUES (?)", ("Clinic X",))
    db_conn.execute("INSERT INTO patients (name, email) VALUES (?, ?)", ("Pat A", "pa@example.com"))
    db_conn.execute("INSERT INTO patients (name, email) VALUES (?, ?)", ("Pat B", "pb@example.com"))
    db_conn.execute("INSERT INTO doctor_clinics (doctor_id, clinic_id) VALUES (1, 1)")
    db_conn.execute(
        """
        INSERT INTO appointments (patient_id, doctor_id, location_id, appt_date, appt_time, status)
        VALUES (1, 1, 1, '2026-12-21', '11:00', 'CANCELLED')
        """
    )
    db_conn.execute(
        """
        INSERT INTO appointments (patient_id, doctor_id, location_id, appt_date, appt_time, status)
        VALUES (2, 1, 1, '2026-12-21', '11:00', 'BOOKED')
        """
    )
    count = db_conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    assert count == 2


def test_invalid_leave_date_range_rejected(db_conn):
    db_conn.execute(
        "INSERT INTO doctors (name, speciality) VALUES (?, ?)",
        ("Dr. Leave", "Gynecology"),
    )
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            """
            INSERT INTO doctor_leaves (doctor_id, start_date, end_date, reason)
            VALUES (1, '2026-12-25', '2026-12-20', 'Conference')
            """
        )


def test_unlinked_doctor_clinic_appointment_rejected(db_conn):
    db_conn.execute(
        "INSERT INTO doctors (name, speciality) VALUES (?, ?)",
        ("Dr. Unlinked", "Cardiology"),
    )
    db_conn.execute("INSERT INTO clinics (name) VALUES (?)", ("Clinic Z",))
    db_conn.execute("INSERT INTO patients (name) VALUES (?)", ("Pat Z",))
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            """
            INSERT INTO appointments (patient_id, doctor_id, location_id, appt_date, appt_time, status)
            VALUES (1, 1, 1, '2026-12-21', '09:00', 'BOOKED')
            """
        )
