"""Doctor management endpoints.

Owner: Agent 2 (`feature/doctor-clinic`)
"""

import sqlite3
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator

from database import get_connection
from routers.admin import router as shared_admin_router


router = APIRouter(prefix="/doctors", tags=["Doctors"])
admin_router = APIRouter(prefix="/doctors", tags=["Admin - Doctors"])


class DoctorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    speciality: str = Field(min_length=1, max_length=150)
    email: Optional[str] = Field(default=None, max_length=254)
    phone: Optional[str] = Field(default=None, max_length=30)
    qualification: Optional[str] = Field(default=None, max_length=200)
    experience_years: Optional[int] = Field(default=None, ge=0, le=100)
    clinic_ids: List[int] = Field(default_factory=list)

    @field_validator("name", "speciality")
    @classmethod
    def required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("invalid email format")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if not all(char.isdigit() or char in "+- ()" for char in value):
            raise ValueError("invalid phone format")
        digits = "".join(char for char in value if char.isdigit())
        if not 5 <= len(digits) <= 20:
            raise ValueError("invalid phone format")
        return value

    @field_validator("qualification")
    @classmethod
    def optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("clinic_ids")
    @classmethod
    def validate_clinic_ids(cls, values: List[int]) -> List[int]:
        if len(set(values)) != len(values):
            raise ValueError("clinic_ids must not contain duplicates")
        if any(value <= 0 for value in values):
            raise ValueError("clinic_ids must be positive")
        return values


class DoctorUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    speciality: Optional[str] = Field(default=None, min_length=1, max_length=150)
    email: Optional[str] = Field(default=None, max_length=254)
    phone: Optional[str] = Field(default=None, max_length=30)
    qualification: Optional[str] = Field(default=None, max_length=200)
    experience_years: Optional[int] = Field(default=None, ge=0, le=100)


class DoctorClinicAssociation(BaseModel):
    clinic_id: int = Field(gt=0)
    is_primary: int = Field(default=0)

    @field_validator("is_primary")
    @classmethod
    def validate_primary(cls, value: int) -> int:
        if value not in (0, 1):
            raise ValueError("is_primary must be 0 or 1")
        return value


def _get_clinics_for_doctor(conn: sqlite3.Connection, doctor_id: int) -> list[dict]:
    rows = conn.execute(
        """
        SELECT c.clinic_id, c.name, dc.is_primary
        FROM doctor_clinics dc
        JOIN clinics c ON c.clinic_id = dc.clinic_id
        WHERE dc.doctor_id = ?
        ORDER BY dc.is_primary DESC, c.name
        """,
        (doctor_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def _doctor_response(conn: sqlite3.Connection, doctor_id: int) -> Optional[dict]:
    row = conn.execute(
        "SELECT * FROM doctors WHERE doctor_id = ?", (doctor_id,)
    ).fetchone()
    if row is None:
        return None
    result = dict(row)
    result["clinics"] = _get_clinics_for_doctor(conn, doctor_id)
    return result


@router.get("", response_model=None)
@router.get("/", include_in_schema=False)
def list_doctors(
    name: Optional[str] = Query(default=None),
    speciality: Optional[str] = Query(default=None),
    clinic_id: Optional[int] = Query(default=None, gt=0),
):
    conn = get_connection()
    try:
        sql = "SELECT DISTINCT d.* FROM doctors d"
        params: list = []
        joins = ""
        where = []
        if clinic_id is not None:
            joins += " JOIN doctor_clinics dc ON dc.doctor_id = d.doctor_id"
            where.append("dc.clinic_id = ?")
            params.append(clinic_id)
        if name:
            where.append("LOWER(d.name) LIKE LOWER(?)")
            params.append(f"%{name.strip()}%")
        if speciality:
            where.append("LOWER(d.speciality) LIKE LOWER(?)")
            params.append(f"%{speciality.strip()}%")
        sql += joins
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY d.name"
        rows = conn.execute(sql, tuple(params)).fetchall()
        return [
            {**dict(row), "clinics": _get_clinics_for_doctor(conn, row["doctor_id"])}
            for row in rows
        ]
    finally:
        conn.close()


@router.get("/search", response_model=None)
def search_doctors(
    name: Optional[str] = Query(default=None),
    speciality: Optional[str] = Query(default=None),
    clinic_id: Optional[int] = Query(default=None, gt=0),
):
    return list_doctors(name=name, speciality=speciality, clinic_id=clinic_id)


@router.get("/{doctor_id}", response_model=None)
def get_doctor(doctor_id: int):
    conn = get_connection()
    try:
        result = _doctor_response(conn, doctor_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Doctor not found")
        return result
    finally:
        conn.close()


@admin_router.post("", status_code=status.HTTP_201_CREATED)
@admin_router.post("/", include_in_schema=False)
def create_doctor(payload: DoctorCreate):
    conn = get_connection()
    try:
        if payload.email:
            existing = conn.execute(
                "SELECT 1 FROM doctors WHERE email = ?", (payload.email,)
            ).fetchone()
            if existing:
                raise HTTPException(status_code=409, detail="A doctor with this email already exists")

        existing = conn.execute(
            "SELECT 1 FROM doctors WHERE LOWER(name) = LOWER(?) AND LOWER(speciality) = LOWER(?)",
            (payload.name, payload.speciality),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Duplicate doctor record")

        for clinic_id in payload.clinic_ids:
            if conn.execute(
                "SELECT 1 FROM clinics WHERE clinic_id = ?", (clinic_id,)
            ).fetchone() is None:
                raise HTTPException(status_code=400, detail=f"Clinic {clinic_id} does not exist")

        conn.execute("BEGIN")
        cursor = conn.execute(
            """
            INSERT INTO doctors (name, speciality, email, phone, qualification, experience_years)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (payload.name, payload.speciality, payload.email, payload.phone,
             payload.qualification, payload.experience_years),
        )
        doctor_id = cursor.lastrowid
        for index, clinic_id in enumerate(payload.clinic_ids):
            conn.execute(
                """
                INSERT INTO doctor_clinics (doctor_id, clinic_id, is_primary)
                VALUES (?, ?, ?)
                """,
                (doctor_id, clinic_id, 1 if index == 0 else 0),
            )
        conn.commit()
        return _doctor_response(conn, doctor_id)
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Duplicate or invalid doctor data") from exc
    finally:
        conn.close()


@admin_router.put("/{doctor_id}")
def update_doctor(doctor_id: int, payload: DoctorUpdate):
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT * FROM doctors WHERE doctor_id = ?", (doctor_id,)
        ).fetchone()
        if existing is None:
            raise HTTPException(status_code=404, detail="Doctor not found")

        fields = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
        cleaned = {}
        for key, value in fields.items():
            if value is not None and isinstance(value, str):
                value = value.strip()
                if key in ("name", "speciality") and not value:
                    raise HTTPException(status_code=422, detail=f"{key} must not be empty")
            cleaned[key] = value

        if not cleaned:
            return _doctor_response(conn, doctor_id)

        if cleaned.get("email"):
            duplicate = conn.execute(
                "SELECT 1 FROM doctors WHERE email = ? AND doctor_id != ?",
                (cleaned["email"], doctor_id),
            ).fetchone()
            if duplicate:
                raise HTTPException(status_code=409, detail="A doctor with this email already exists")
            if "@" not in cleaned["email"] or "." not in cleaned["email"].rsplit("@", 1)[-1]:
                raise HTTPException(status_code=422, detail="invalid email format")

        name = cleaned.get("name", existing["name"])
        speciality = cleaned.get("speciality", existing["speciality"])
        duplicate = conn.execute(
            """
            SELECT 1 FROM doctors
            WHERE LOWER(name) = LOWER(?) AND LOWER(speciality) = LOWER(?)
              AND doctor_id != ?
            """,
            (name, speciality, doctor_id),
        ).fetchone()
        if duplicate:
            raise HTTPException(status_code=409, detail="Duplicate doctor record")

        assignments = ", ".join(f"{key} = ?" for key in cleaned)
        conn.execute(
            f"UPDATE doctors SET {assignments} WHERE doctor_id = ?",
            tuple(cleaned.values()) + (doctor_id,),
        )
        conn.commit()
        return _doctor_response(conn, doctor_id)
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Duplicate or invalid doctor data") from exc
    finally:
        conn.close()


@admin_router.post("/{doctor_id}/clinics", status_code=status.HTTP_201_CREATED)
def associate_doctor_clinic(doctor_id: int, payload: DoctorClinicAssociation):
    conn = get_connection()
    try:
        if conn.execute(
            "SELECT 1 FROM doctors WHERE doctor_id = ?", (doctor_id,)
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Doctor not found")
        if conn.execute(
            "SELECT 1 FROM clinics WHERE clinic_id = ?", (payload.clinic_id,)
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Clinic not found")

        existing = conn.execute(
            "SELECT 1 FROM doctor_clinics WHERE doctor_id = ? AND clinic_id = ?",
            (doctor_id, payload.clinic_id),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Doctor-clinic association already exists")

        conn.execute("BEGIN")
        conn.execute(
            """
            INSERT INTO doctor_clinics (doctor_id, clinic_id, is_primary)
            VALUES (?, ?, ?)
            """,
            (doctor_id, payload.clinic_id, payload.is_primary),
        )
        conn.commit()
        return {
            "doctor_id": doctor_id,
            "clinic_id": payload.clinic_id,
            "is_primary": payload.is_primary,
        }
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Doctor-clinic association is invalid") from exc
    finally:
        conn.close()


def create_gynecology_doctor(
    clinic_id: Optional[int] = None,
    name: str = "Dr. Meera Nair",
    email: Optional[str] = "meera.nair@clinic.org",
    phone: Optional[str] = "9876500001",
    qualification: Optional[str] = "MS OBG",
    experience_years: Optional[int] = 8,
    conn: Optional[sqlite3.Connection] = None,
) -> dict:
    """Create and associate a demonstration Gynecology doctor atomically."""
    owns_connection = conn is None
    if conn is None:
        conn = get_connection()
    try:
        if clinic_id is None:
            clinic = conn.execute(
                "SELECT clinic_id FROM clinics ORDER BY clinic_id LIMIT 1"
            ).fetchone()
            if clinic is None:
                raise HTTPException(status_code=400, detail="No existing clinic is available")
            clinic_id = clinic["clinic_id"]
        elif conn.execute(
            "SELECT 1 FROM clinics WHERE clinic_id = ?", (clinic_id,)
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Clinic not found")

        if email:
            existing = conn.execute(
                "SELECT doctor_id FROM doctors WHERE email = ?", (email,)
            ).fetchone()
            if existing:
                raise HTTPException(status_code=409, detail="A doctor with this email already exists")

        conn.execute("BEGIN")
        cursor = conn.execute(
            """
            INSERT INTO doctors (name, speciality, email, phone, qualification, experience_years)
            VALUES (?, 'Gynecology', ?, ?, ?, ?)
            """,
            (name, email, phone, qualification, experience_years),
        )
        doctor_id = cursor.lastrowid
        conn.execute(
            """
            INSERT INTO doctor_clinics (doctor_id, clinic_id, is_primary)
            VALUES (?, ?, 1)
            """,
            (doctor_id, clinic_id),
        )
        conn.commit()
        result = _doctor_response(conn, doctor_id)
        if result is None:
            raise RuntimeError("Failed to retrieve created Gynecology doctor")
        return result
    except HTTPException:
        conn.rollback()
        raise
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise HTTPException(status_code=409, detail="Duplicate doctor or invalid clinic association") from exc
    finally:
        if owns_connection:
            conn.close()


@admin_router.post("/gynecology-demo", status_code=status.HTTP_201_CREATED)
def gynecology_demo(clinic_id: Optional[int] = Query(default=None, gt=0)):
    return create_gynecology_doctor(clinic_id=clinic_id)


# Register on the shared admin router; main.py already includes this router.
shared_admin_router.include_router(admin_router)
