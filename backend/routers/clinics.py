"""Clinic management endpoints.

Owner: Agent 2 (`feature/doctor-clinic`)
"""

import sqlite3
from typing import Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from database import get_connection
from routers.admin import router as shared_admin_router


router = APIRouter(prefix="/clinics", tags=["Clinics"])
admin_router = APIRouter(prefix="/clinics", tags=["Admin - Clinics"])


class ClinicCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    city: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("address", "city", "phone")
    @classmethod
    def normalize_optional(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


@router.get("", response_model=None)
@router.get("/", include_in_schema=False)
def list_clinics():
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM clinics ORDER BY name").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/{clinic_id}", response_model=None)
def get_clinic(clinic_id: int):
    conn = get_connection()
    try:
        clinic = conn.execute(
            "SELECT * FROM clinics WHERE clinic_id = ?", (clinic_id,)
        ).fetchone()
        if clinic is None:
            raise HTTPException(status_code=404, detail="Clinic not found")
        doctors = conn.execute(
            """
            SELECT d.doctor_id, d.name, d.speciality, dc.is_primary
            FROM doctor_clinics dc
            JOIN doctors d ON d.doctor_id = dc.doctor_id
            WHERE dc.clinic_id = ?
            ORDER BY d.name
            """,
            (clinic_id,),
        ).fetchall()
        result = dict(clinic)
        result["doctors"] = [dict(row) for row in doctors]
        return result
    finally:
        conn.close()


@router.get("/{clinic_id}/doctors", response_model=None)
def list_clinic_doctors(clinic_id: int):
    conn = get_connection()
    try:
        if conn.execute(
            "SELECT 1 FROM clinics WHERE clinic_id = ?", (clinic_id,)
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Clinic not found")
        rows = conn.execute(
            """
            SELECT d.doctor_id, d.name, d.speciality, d.email, d.phone,
                   d.qualification, d.experience_years,
                   dc.is_primary, dc.assigned_at
            FROM doctor_clinics dc
            JOIN doctors d ON d.doctor_id = dc.doctor_id
            WHERE dc.clinic_id = ?
            ORDER BY d.name
            """,
            (clinic_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@admin_router.post("", status_code=status.HTTP_201_CREATED)
@admin_router.post("/", include_in_schema=False)
def create_clinic(payload: ClinicCreate):
    conn = get_connection()
    try:
        conn.execute("BEGIN")
        cursor = conn.execute(
            """
            INSERT INTO clinics (name, address, city, phone)
            VALUES (?, ?, ?, ?)
            """,
            (payload.name, payload.address, payload.city, payload.phone),
        )
        clinic_id = cursor.lastrowid
        conn.commit()
        row = conn.execute(
            "SELECT * FROM clinics WHERE clinic_id = ?", (clinic_id,)
        ).fetchone()
        return dict(row)
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(status_code=409, detail="A clinic with this name already exists") from exc
    finally:
        conn.close()


# Register on the shared admin router; main.py already includes this router.
shared_admin_router.include_router(admin_router)
