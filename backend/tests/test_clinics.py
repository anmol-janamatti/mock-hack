

def test_clinic_crud_and_doctors(client):
    created = client.post(
        "/admin/clinics",
        json={
            "name": "North Care Clinic",
            "address": "44 Park Ave",
            "city": "Bengaluru",
            "phone": "080-22223333",
        },
    )
    assert created.status_code == 201
    clinic_id = created.json()["clinic_id"]

    doctor = client.post(
        "/admin/doctors",
        json={
            "name": "Dr. Asha Rao",
            "speciality": "Pediatrics",
            "email": "asha.rao@clinic.org",
            "clinic_ids": [clinic_id],
        },
    )
    assert doctor.status_code == 201

    assert client.get("/clinics").status_code == 200
    detail = client.get(f"/clinics/{clinic_id}")
    assert detail.status_code == 200
    assert detail.json()["doctors"][0]["name"] == "Dr. Asha Rao"

    associated = client.get(f"/clinics/{clinic_id}/doctors")
    assert associated.status_code == 200
    assert associated.json()[0]["is_primary"] == 1

    assert client.get("/clinics/99999").status_code == 404
    assert client.get("/clinics/99999/doctors").status_code == 404


def test_duplicate_clinic(client):
    first = client.post("/admin/clinics", json={"name": "Unique Clinic"})
    second = client.post("/admin/clinics", json={"name": "Unique Clinic"})
    assert first.status_code == 201
    assert second.status_code == 409
