from __future__ import annotations

from sqlalchemy import select

from app.models.event_settings import EventSettings
from app.models.pass_model import Pass
from tests.conftest import auth_header


def test_successful_registration_and_raw_qr_not_stored(client, db, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    res = client.post(
        "/api/students",
        json={
            "full_name": "Aarav Sharma",
            "email": "Aarav.Sharma@College.edu",
            "roll_number": "26CS-001",
            "mobile_number": "9876543210",
            "branch": "CSE – Cyber Security",
            "academic_year": "2nd Year",
            "payment_mode": "Online",
        },
        headers=op_hdr,
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["student"]["normalized_roll_number"] == "26CS001"
    assert body["student"]["email"] == "aarav.sharma@college.edu"
    assert body["student"]["payment_mode"] == "Online"
    assert body["student"]["branch"] == "CSE – Cyber Security"
    assert body["student"]["academic_year"] == "2nd Year"
    assert body["student"]["created_by_username"] == "operator1"
    raw_token = body["pass_info"]["qr_token"]
    assert raw_token.startswith("FW26-")
    assert "Aarav" not in raw_token
    assert "26CS" not in raw_token

    # Verify DB stores only the hash, NEVER the raw token
    stored = db.scalar(select(Pass).where(Pass.pass_id == body["pass_info"]["pass_id"]))
    assert stored is not None
    assert stored.qr_token_hash != raw_token
    assert raw_token not in stored.qr_token_hash
    assert len(stored.qr_token_hash) == 64


def test_duplicate_roll_number_normalized_rejected(client, seeded_users):
    op1 = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    op2 = auth_header(client, "operator2", seeded_users["operator2"]["password"])

    payload = {
        "full_name": "Priya Patel",
        "email": "priya@college.edu",
        "roll_number": "26IT-042",
        "mobile_number": "9123456780",
        "branch": "IT",
        "academic_year": "1st Year",
        "payment_mode": "Cash",
    }
    assert client.post("/api/students", json=payload, headers=op1).status_code == 201

    # Different casing and separator must still normalize to the same roll number and be rejected
    dup_payload = {**payload, "full_name": "Priya Duplicate", "roll_number": "  26it 042  "}
    dup_res = client.post("/api/students", json=dup_payload, headers=op2)
    assert dup_res.status_code == 409
    assert dup_res.json()["code"] == "DUPLICATE_ROLL_NUMBER"


def test_invalid_student_data_rejected(client, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    res = client.post(
        "/api/students",
        json={
            "full_name": "A",
            "email": "not-an-email",
            "roll_number": "X",
            "mobile_number": "123",
            "branch": "",
            "academic_year": "1st Year",
            "payment_mode": "Card",
        },
        headers=op_hdr,
    )
    assert res.status_code == 422


def test_registration_capacity_enforced(client, db, seeded_users):
    cfg = db.get(EventSettings, 1)
    assert cfg is not None
    cfg.registration_capacity = 2
    db.commit()

    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    for idx in (1, 2):
        r = client.post(
            "/api/students",
            json={
                "full_name": f"Student {idx}",
                "email": f"student{idx}@college.edu",
                "roll_number": f"26CAP{idx:03d}",
                "mobile_number": "9876543210",
                "branch": "CSE",
                "academic_year": "1st Year",
                "payment_mode": "Cash",
            },
            headers=op_hdr,
        )
        assert r.status_code == 201

    r3 = client.post(
        "/api/students",
        json={
            "full_name": "Student Overflow",
            "email": "overflow@college.edu",
            "roll_number": "26CAP003",
            "mobile_number": "9876543210",
            "branch": "CSE",
            "academic_year": "1st Year",
            "payment_mode": "Online",
        },
        headers=op_hdr,
    )
    assert r3.status_code == 409
    assert r3.json()["code"] == "CAPACITY_REACHED"
