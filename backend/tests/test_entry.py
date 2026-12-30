from __future__ import annotations

from sqlalchemy import select

from app.models.entry_log import EntryLog
from tests.conftest import auth_header


def _register_student(client, hdr, roll, name="Test Student"):
    res = client.post(
        "/api/students",
        json={
            "full_name": name,
            "email": f"{roll.lower()}@college.edu",
            "roll_number": roll,
            "mobile_number": "9876543210",
            "branch": "CSE",
            "academic_year": "1st Year",
            "payment_mode": "Cash",
        },
        headers=hdr,
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_qr_first_scan_approved_second_rejected(client, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])
    reg = _register_student(client, op_hdr, "26QR001", "Meera Krishnan")
    token = reg["pass_info"]["qr_token"]

    first = client.post("/api/entry/qr/verify", json={"qr_token": token}, headers=gate_hdr)
    assert first.status_code == 200
    assert first.json()["approved"] is True
    assert first.json()["message"] == "ENTRY APPROVED"
    assert first.json()["verification_method"] == "QR_SCAN"

    second = client.post("/api/entry/qr/verify", json={"qr_token": token}, headers=gate_hdr)
    assert second.status_code == 409
    assert second.json()["approved"] is False
    assert second.json()["result"] == "ALREADY_CHECKED_IN"
    assert second.json()["message"] == "ALREADY CHECKED IN"
    assert second.json()["checked_in_at"] is not None


def test_invalid_qr_token_rejected_and_logged(client, db, seeded_users):
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])
    res = client.post("/api/entry/qr/verify", json={"qr_token": "FW26-does-not-exist-999"}, headers=gate_hdr)
    assert res.status_code == 404
    assert res.json()["result"] == "INVALID_PASS"
    assert res.json()["message"] == "INVALID PASS"

    log = db.scalar(select(EntryLog).where(EntryLog.result == "INVALID_PASS"))
    assert log is not None
    assert log.verification_method == "QR_SCAN"


def test_manual_verification_full_workflow_and_audit(client, db, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])
    reg = _register_student(client, op_hdr, "26MAN-001", "Kabir Mehta")
    qr_token = reg["pass_info"]["qr_token"]

    # Partial roll number must NOT match (exact match required)
    partial = client.post("/api/entry/manual/lookup", json={"roll_number": "26MAN"}, headers=gate_hdr)
    assert partial.status_code == 404
    assert partial.json()["result"] == "NOT_FOUND"

    # Normalized exact roll number matches
    lookup = client.post("/api/entry/manual/lookup", json={"roll_number": "26man 001"}, headers=gate_hdr)
    assert lookup.status_code == 200
    assert lookup.json()["found"] is True
    assert lookup.json()["eligible_for_entry"] is True

    # Confirming WITHOUT physical College ID checkbox must be rejected
    no_id = client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": "26MAN-001", "id_card_confirmed": False},
        headers=gate_hdr,
    )
    assert no_id.status_code == 400
    assert no_id.json()["approved"] is False

    # Confirming WITH physical College ID checkbox succeeds
    ok = client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": "26MAN-001", "id_card_confirmed": True},
        headers=gate_hdr,
    )
    assert ok.status_code == 200
    assert ok.json()["approved"] is True
    assert ok.json()["message"] == "ENTRY APPROVED – MANUAL VERIFICATION"
    assert ok.json()["verification_method"] == "MANUAL_ROLL_NUMBER"

    # Second manual confirmation MUST be rejected
    again = client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": "26MAN-001", "id_card_confirmed": True},
        headers=gate_hdr,
    )
    assert again.status_code == 409
    assert again.json()["result"] == "ALREADY_CHECKED_IN"

    # Subsequent QR scan AFTER manual check-in MUST be rejected!
    qr_after = client.post("/api/entry/qr/verify", json={"qr_token": qr_token}, headers=gate_hdr)
    assert qr_after.status_code == 409
    assert qr_after.json()["result"] == "ALREADY_CHECKED_IN"

    # Audit log must record MANUAL_ROLL_NUMBER approval with id_card_confirmed=True
    approved_log = db.scalar(
        select(EntryLog).where(
            EntryLog.verification_method == "MANUAL_ROLL_NUMBER",
            EntryLog.result == "APPROVED",
        )
    )
    assert approved_log is not None
    assert approved_log.id_card_confirmed is True


def test_manual_verification_after_qr_checkin_rejected(client, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])
    reg = _register_student(client, op_hdr, "26XCHK001", "Sneha Rao")

    # QR check-in first
    assert client.post("/api/entry/qr/verify", json={"qr_token": reg["pass_info"]["qr_token"]}, headers=gate_hdr).status_code == 200

    # Manual lookup shows already checked in
    lookup = client.post("/api/entry/manual/lookup", json={"roll_number": "26XCHK001"}, headers=gate_hdr)
    assert lookup.status_code == 200
    assert lookup.json()["eligible_for_entry"] is False
    assert lookup.json()["result"] == "ALREADY_CHECKED_IN"

    # Manual confirm MUST reject
    confirm = client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": "26XCHK001", "id_card_confirmed": True},
        headers=gate_hdr,
    )
    assert confirm.status_code == 409
    assert confirm.json()["result"] == "ALREADY_CHECKED_IN"


def test_manual_verification_of_revoked_pass_rejected(client, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])
    reg = _register_student(client, op_hdr, "26REV001", "Devika Sen")

    client.post(f"/api/passes/{reg['pass_info']['id']}/revoke", json={"reason": "Invalid registration"}, headers=admin_hdr)

    lookup = client.post("/api/entry/manual/lookup", json={"roll_number": "26REV001"}, headers=gate_hdr)
    assert lookup.status_code == 200
    assert lookup.json()["eligible_for_entry"] is False
    assert lookup.json()["result"] == "REVOKED"

    confirm = client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": "26REV001", "id_card_confirmed": True},
        headers=gate_hdr,
    )
    assert confirm.status_code == 409
    assert confirm.json()["result"] == "REVOKED"
