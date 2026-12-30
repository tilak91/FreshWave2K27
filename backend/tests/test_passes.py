from __future__ import annotations

from tests.conftest import auth_header


def _register_one(client, hdr, roll="26PASS001", name="Rohan Verma"):
    res = client.post(
        "/api/students",
        json={
            "full_name": name,
            "email": f"{roll.lower()}@college.edu",
            "roll_number": roll,
            "mobile_number": "9876500001",
            "branch": "ECE",
            "academic_year": "1st Year",
            "payment_mode": "Cash",
        },
        headers=hdr,
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_pdf_generation_and_token_mismatch(client, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    reg = _register_one(client, op_hdr)
    pass_id = reg["pass_info"]["pass_id"]
    token = reg["pass_info"]["qr_token"]

    ok_pdf = client.post(f"/api/passes/{pass_id}/pdf", json={"qr_token": token}, headers=op_hdr)
    assert ok_pdf.status_code == 200
    assert ok_pdf.headers["content-type"] == "application/pdf"
    assert ok_pdf.content.startswith(b"%PDF")

    bad_pdf = client.post(
        f"/api/passes/{pass_id}/pdf",
        json={"qr_token": "FW26-wrong-token-value-123456"},
        headers=op_hdr,
    )
    assert bad_pdf.status_code == 403


def test_revoke_and_replacement_pass_flow(client, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])

    reg = _register_one(client, op_hdr, roll="26REP001")
    old_pass_db_id = reg["pass_info"]["id"]
    old_token = reg["pass_info"]["qr_token"]

    # Revoke pass
    rev = client.post(
        f"/api/passes/{old_pass_db_id}/revoke",
        json={"reason": "Student lost original phone"},
        headers=admin_hdr,
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "REVOKED"

    # Scanning revoked pass must fail
    scan_revoked = client.post("/api/entry/qr/verify", json={"qr_token": old_token}, headers=gate_hdr)
    assert scan_revoked.status_code == 409
    assert scan_revoked.json()["result"] == "REVOKED"

    # Issue replacement pass
    rep = client.post(
        f"/api/passes/{old_pass_db_id}/replace",
        json={"reason": "Reissued after ID verification"},
        headers=admin_hdr,
    )
    assert rep.status_code == 200
    new_token = rep.json()["pass_info"]["qr_token"]
    assert new_token != old_token

    # Old revoked token still fails
    assert client.post("/api/entry/qr/verify", json={"qr_token": old_token}, headers=gate_hdr).status_code == 409

    # New replacement pass succeeds!
    scan_new = client.post("/api/entry/qr/verify", json={"qr_token": new_token}, headers=gate_hdr)
    assert scan_new.status_code == 200
    assert scan_new.json()["approved"] is True
    assert scan_new.json()["message"] == "ENTRY APPROVED"
