"""CSV/Excel ingestion for doctor and clinic records."""

from pathlib import Path
import re
import sqlite3
from typing import Optional

import pandas as pd

from database import get_connection


DOCTOR_ALIASES = {
    "doctor_id": "doctor_id",
    "name": "name",
    "doctor_name": "name",
    "speciality": "speciality",
    "specialty": "speciality",
    "email": "email",
    "phone": "phone",
    "qualification": "qualification",
    "experience_years": "experience_years",
    "experience": "experience_years",
    "clinic_id": "clinic_id",
    "clinic": "clinic_id",
    "clinic_name": "clinic_name",
}

CLINIC_ALIASES = {
    "clinic_id": "clinic_id",
    "name": "name",
    "clinic_name": "name",
    "address": "address",
    "city": "city",
    "phone": "phone",
}


def normalize_column_name(column: object) -> str:
    name = str(column).strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_")


def inspect_columns(file_path: str | Path) -> list[str]:
    frame = read_data_file(file_path)
    return list(frame.columns)


def read_data_file(file_path: str | Path) -> pd.DataFrame:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(path)
    elif suffix in (".xlsx", ".xls"):
        frame = pd.read_excel(path)
    else:
        raise ValueError("Unsupported file type. Use CSV or Excel.")
    frame.columns = [normalize_column_name(column) for column in frame.columns]
    return frame


def read_csv(file_path: str | Path) -> pd.DataFrame:
    return pd.read_csv(file_path).rename(
        columns={column: normalize_column_name(column) for column in pd.read_csv(file_path).columns}
    )


def read_excel(file_path: str | Path) -> pd.DataFrame:
    frame = pd.read_excel(file_path)
    frame.columns = [normalize_column_name(column) for column in frame.columns]
    return frame


def clean_dataframe(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    cleaned.columns = [normalize_column_name(column) for column in cleaned.columns]
    cleaned = cleaned.dropna(how="all")
    cleaned = cleaned.where(pd.notna(cleaned), None)
    for column in cleaned.columns:
        if cleaned[column].dtype == object:
            cleaned[column] = cleaned[column].apply(
                lambda value: value.strip() if isinstance(value, str) else value
            )
    return cleaned


def _clean_text(value) -> Optional[str]:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _to_int(value) -> Optional[int]:
    if value is None or pd.isna(value):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _valid_email(value: Optional[str]) -> bool:
    return value is None or bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value))


def validate_doctor_record(record: dict) -> tuple[bool, list[str], dict]:
    reasons = []
    name = _clean_text(record.get("name"))
    speciality = _clean_text(record.get("speciality"))
    email = _clean_text(record.get("email"))
    phone = _clean_text(record.get("phone"))
    qualification = _clean_text(record.get("qualification"))
    experience = _to_int(record.get("experience_years"))

    if not name:
        reasons.append("Missing doctor name")
    if not speciality:
        reasons.append("Missing speciality")
    if email and not _valid_email(email):
        reasons.append("Invalid email")
    if record.get("experience_years") not in (None, "") and experience is None:
        reasons.append("Invalid data format: experience_years")
    elif experience is not None and experience < 0:
        reasons.append("Invalid data format: experience_years")

    cleaned = {
        "name": name,
        "speciality": speciality,
        "email": email,
        "phone": phone,
        "qualification": qualification,
        "experience_years": experience,
        "clinic_id": _to_int(record.get("clinic_id")),
        "clinic_name": _clean_text(record.get("clinic_name")),
    }
    return not reasons, reasons, cleaned


def validate_clinic_record(record: dict) -> tuple[bool, list[str], dict]:
    reasons = []
    name = _clean_text(record.get("name"))
    if not name:
        reasons.append("Missing clinic name")
    cleaned = {
        "name": name,
        "address": _clean_text(record.get("address")),
        "city": _clean_text(record.get("city")),
        "phone": _clean_text(record.get("phone")),
    }
    return not reasons, reasons, cleaned


def identifying_duplicate_type(record_type: str, record: dict, conn: sqlite3.Connection) -> Optional[str]:
    if record_type == "doctor":
        name = _clean_text(record.get("name"))
        speciality = _clean_text(record.get("speciality"))
        email = _clean_text(record.get("email"))
        if email:
            if conn.execute(
                "SELECT 1 FROM doctors WHERE email = ?", (email,)
            ).fetchone():
                return "Duplicate doctor"
        if name and speciality:
            if conn.execute(
                "SELECT 1 FROM doctors WHERE LOWER(name) = LOWER(?) AND LOWER(speciality) = LOWER(?)",
                (name, speciality),
            ).fetchone():
                return "Duplicate doctor"
    elif record_type == "clinic":
        name = _clean_text(record.get("name"))
        if name and conn.execute(
            "SELECT 1 FROM clinics WHERE LOWER(name) = LOWER(?)", (name,)
        ).fetchone():
            return "Duplicate clinic"
    return None


def check_foreign_key_references(record: dict, conn: sqlite3.Connection) -> Optional[str]:
    clinic_id = record.get("clinic_id")
    clinic_name = record.get("clinic_name")
    if clinic_id is not None:
        if conn.execute(
            "SELECT 1 FROM clinics WHERE clinic_id = ?", (clinic_id,)
        ).fetchone() is None:
            return f"Invalid clinic reference: clinic_id {clinic_id}"
    elif clinic_name:
        if conn.execute(
            "SELECT 1 FROM clinics WHERE LOWER(name) = LOWER(?)", (clinic_name,)
        ).fetchone() is None:
            return f"Invalid clinic reference: {clinic_name}"
    return None


def _infer_record_type(frame: pd.DataFrame) -> str:
    columns = set(frame.columns)
    if "speciality" in columns or "specialty" in columns or "doctor_name" in columns:
        return "doctor"
    if "city" in columns or "address" in columns or "clinic_name" in columns:
        return "clinic"
    if "name" in columns:
        return "doctor"
    return "unknown"


def ingest_dataframe(
    frame: pd.DataFrame,
    record_type: str = "auto",
    conn: Optional[sqlite3.Connection] = None,
) -> dict:
    frame = clean_dataframe(frame)
    if record_type == "auto":
        record_type = _infer_record_type(frame)

    owns_connection = conn is None
    if conn is None:
        conn = get_connection()

    summary = {
        "total_records": int(len(frame)),
        "total_input_records": int(len(frame)),
        "successfully_inserted": 0,
        "inserted_records": 0,
        "skipped_duplicates": 0,
        "rejected_records": 0,
        "rejection_reasons": [],
        "rejected": [],
    }

    try:
        conn.execute("BEGIN")
        for index, row in frame.iterrows():
            record = row.to_dict()
            normalized = {}
            aliases = DOCTOR_ALIASES if record_type == "doctor" else CLINIC_ALIASES
            for column, value in record.items():
                key = aliases.get(column, column)
                normalized[key] = value

            if record_type == "doctor":
                valid, reasons, cleaned = validate_doctor_record(normalized)
            elif record_type == "clinic":
                valid, reasons, cleaned = validate_clinic_record(normalized)
            else:
                valid, reasons, cleaned = False, ["Invalid data format: unknown record type"], {}

            if valid:
                reasons = []
                duplicate = identifying_duplicate_type(record_type, cleaned, conn)
                if duplicate:
                    summary["skipped_duplicates"] += 1
                    continue

            if valid and record_type == "doctor":
                fk_reason = check_foreign_key_references(cleaned, conn)
                if fk_reason:
                    reasons.append(fk_reason)
                    valid = False

            if not valid:
                summary["rejected_records"] += 1
                summary["rejected"].append({
                    "row": int(index) + 2,
                    "record": normalized,
                    "reasons": reasons,
                })
                summary["rejection_reasons"].extend(reasons)
                continue

            if record_type == "clinic":
                cursor = conn.execute(
                    """
                    INSERT INTO clinics (name, address, city, phone)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        cleaned["name"],
                        cleaned["address"],
                        cleaned["city"],
                        cleaned["phone"],
                    ),
                )
                summary["successfully_inserted"] += 1
                summary["inserted_records"] += 1
                continue

            cursor = conn.execute(
                """
                INSERT INTO doctors (name, speciality, email, phone, qualification, experience_years)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cleaned["name"],
                    cleaned["speciality"],
                    cleaned["email"],
                    cleaned["phone"],
                    cleaned["qualification"],
                    cleaned["experience_years"],
                ),
            )
            doctor_id = cursor.lastrowid
            if cleaned["clinic_id"] is not None:
                conn.execute(
                    """
                    INSERT INTO doctor_clinics (doctor_id, clinic_id, is_primary)
                    VALUES (?, ?, 1)
                    """,
                    (doctor_id, cleaned["clinic_id"]),
                )
            elif cleaned["clinic_name"]:
                clinic = conn.execute(
                    "SELECT clinic_id FROM clinics WHERE LOWER(name) = LOWER(?)",
                    (cleaned["clinic_name"],),
                ).fetchone()
                if clinic:
                    conn.execute(
                        """
                        INSERT INTO doctor_clinics (doctor_id, clinic_id, is_primary)
                        VALUES (?, ?, 1)
                        """,
                        (doctor_id, clinic["clinic_id"]),
                    )
            summary["successfully_inserted"] += 1
            summary["inserted_records"] += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        if owns_connection:
            conn.close()
    return summary


def ingest_data_file(
    file_path: str | Path,
    record_type: str = "auto",
    conn: Optional[sqlite3.Connection] = None,
) -> dict:
    frame = read_data_file(file_path)
    return ingest_dataframe(frame, record_type=record_type, conn=conn)


def ingest_csv(file_path: str | Path, record_type: str = "auto", conn=None) -> dict:
    return ingest_dataframe(read_csv(file_path), record_type=record_type, conn=conn)


def ingest_excel(file_path: str | Path, record_type: str = "auto", conn=None) -> dict:
    return ingest_dataframe(read_excel(file_path), record_type=record_type, conn=conn)


process_ingestion_file = ingest_data_file
process_file = ingest_data_file
