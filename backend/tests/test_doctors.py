import pandas as pd

from services.data_ingestion import ingest_csv, ingest_dataframe, ingest_excel


def test_doctor_crud_search_and_association(client, db_conn):
    clinic = client.post(
        "/admin/clinics",
        json={"name": "Central City Clinic", "city": "Bengaluru"},
    )
    assert clinic.status_code == 201
    clinic_id = clinic.json()["clinic_id"]

    created = client.post(
        "/admin/doctors",
        json={
            "name": "Dr. Meera Nair",
            "speciality": "Gynecology",
            "email": "meera.nair@clinic.org",
            "phone": "9876500001",
            "qualification": "MS OBG",
            "experience_years": 8,
            "clinic_ids": [clinic_id],
        },
    )
    assert created.status_code == 201
    doctor_id = created.json()["doctor_id"]

    assert client.get("/doctors").status_code == 200
    assert client.get(f"/doctors/{doctor_id}").json()["name"] == "Dr. Meera Nair"
    assert client.get("/doctors/search", params={"speciality": "gyne"}).json()[0]["doctor_id"] == doctor_id

    duplicate = client.post(
        "/admin/doctors",
        json={"name": "Dr. Meera Nair", "speciality": "Gynecology"},
    )
    assert duplicate.status_code == 409

    updated = client.put(
        f"/admin/doctors/{doctor_id}",
        json={"experience_years": 9},
    )
    assert updated.status_code == 200
    assert updated.json()["experience_years"] == 9

    missing = client.get("/doctors/99999")
    assert missing.status_code == 404


def test_duplicate_association_and_missing_doctor(client):
    clinic = client.post("/admin/clinics", json={"name": "Association Clinic"}).json()
    doctor = client.post(
        "/admin/doctors",
        json={"name": "Dr. Link", "speciality": "Cardiology"},
    ).json()

    first = client.post(
        f"/admin/doctors/{doctor['doctor_id']}/clinics",
        json={"clinic_id": clinic["clinic_id"], "is_primary": 1},
    )
    second = client.post(
        f"/admin/doctors/{doctor['doctor_id']}/clinics",
        json={"clinic_id": clinic["clinic_id"], "is_primary": 1},
    )
    assert first.status_code == 201
    assert second.status_code == 409

    missing = client.post(
        "/admin/doctors/99999/clinics",
        json={"clinic_id": clinic["clinic_id"]},
    )
    assert missing.status_code == 404


def test_csv_dataframe_ingestion_reports_valid_duplicate_and_invalid(db_conn):
    db_conn.execute("INSERT INTO doctors (name, speciality, email) VALUES (?, ?, ?)",
                    ("Dr. Existing", "Pediatrics", "existing@example.com"))
    db_conn.execute("INSERT INTO clinics (name) VALUES (?)", ("CSV Clinic",))
    db_conn.commit()

    frame = pd.DataFrame([
        {"doctor_name": "Dr. Existing", "speciality": "Pediatrics", "email": "existing@example.com"},
        {"doctor_name": "Dr. New", "speciality": "Cardiology", "email": "new@example.com", "clinic_name": "CSV Clinic"},
        {"doctor_name": "", "speciality": "", "email": "bad"},
    ])
    summary = ingest_dataframe(frame, record_type="doctor", conn=db_conn)

    assert summary["total_records"] == 3
    assert summary["successfully_inserted"] == 1
    assert summary["skipped_duplicates"] == 1
    assert summary["rejected_records"] == 1
    assert any("Missing doctor name" in reason for reason in summary["rejection_reasons"])


def test_csv_and_excel_file_ingestion(db_conn, tmp_path):
    csv_path = tmp_path / "doctors.csv"
    pd.DataFrame([
        {"doctor_name": "Dr. CSV", "speciality": "Neurology", "email": "csv@example.com"},
    ]).to_csv(csv_path, index=False)
    csv_summary = ingest_csv(csv_path, record_type="doctor", conn=db_conn)
    assert csv_summary["successfully_inserted"] == 1

    excel_path = tmp_path / "clinics.xlsx"
    pd.DataFrame([
        {"clinic_name": "Excel Clinic", "city": "Pune"},
    ]).to_excel(excel_path, index=False)
    excel_summary = ingest_excel(excel_path, record_type="clinic", conn=db_conn)
    assert excel_summary["successfully_inserted"] == 1
