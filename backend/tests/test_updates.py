from __future__ import annotations

from unittest.mock import patch

from sqlalchemy import func, select

from app.models.audit_log import AuditLog
from app.models.entry_log import EntryLog
from app.models.pass_model import Pass, PassStatus
from app.models.student import Student
from tests.conftest import auth_header


def _register(client, hdr, roll="26UPD001", email="upd@college.edu", payment="Online", branch="CSE – Cyber Security", year="2nd Year"):
    return client.post(
        "/api/students",
        json={
            "full_name": "Updated Student",
            "email": email,
            "roll_number": roll,
            "mobile_number": "9876543210",
            "branch": branch,
            "academic_year": year,
            "payment_mode": payment,
        },
        headers=hdr,
    )


def test_email_delivery_success_and_failure_safe(client, db, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])

    # Success case
    with patch("app.services.student_service.send_pass_email", return_value=(True, "Entry pass PDF emailed.")) as mock_send:
        r1 = _register(client, op_hdr, roll="26MAIL001", email="sent@college.edu")
        assert r1.status_code == 201, r1.text
        assert r1.json()["email_sent"] is True
        mock_send.assert_called_once()
        kwargs = mock_send.call_args.kwargs
        assert kwargs["to_email"] == "sent@college.edu"
        assert kwargs["pdf_bytes"].startswith(b"%PDF")

    # Failure case: registration and pass must still exist ONCE with no rollback/duplicate
    with patch("app.services.student_service.send_pass_email", return_value=(False, "SMTP error")):
        r2 = _register(client, op_hdr, roll="26MAIL002", email="fail@college.edu")
        assert r2.status_code == 201, r2.text
        assert r2.json()["email_sent"] is False
        assert r2.json()["email_message"] == "SMTP error"

    assert db.scalar(select(func.count(Student.id))) == 2
    assert db.scalar(select(func.count(Pass.id))) == 2

    actions = set(db.scalars(select(AuditLog.action)).all())
    assert "PASS_EMAIL_SENT" in actions
    assert "PASS_EMAIL_FAILED" in actions


def test_delete_entry_logs_and_audit_logs_preserve_checkin_status(client, db, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])

    reg = _register(client, op_hdr, roll="26LOGDEL001").json()
    qr_token = reg["pass_info"]["qr_token"]
    pass_db_id = reg["pass_info"]["id"]

    # Check in student via QR
    assert client.post("/api/entry/qr/verify", json={"qr_token": qr_token}, headers=gate_hdr).status_code == 200
    # Generate a second failed scan log
    assert client.post("/api/entry/qr/verify", json={"qr_token": qr_token}, headers=gate_hdr).status_code == 409

    # Non-admins forbidden from deleting logs
    entry_logs = client.get("/api/entry/logs", headers=admin_hdr).json()["items"]
    assert len(entry_logs) == 2
    first_log_id = entry_logs[0]["id"]
    assert client.delete(f"/api/entry/logs/{first_log_id}", headers=op_hdr).status_code == 403
    assert client.delete(f"/api/entry/logs/{first_log_id}", headers=gate_hdr).status_code == 403
    assert client.delete("/api/entry/logs", headers=op_hdr).status_code == 403
    assert client.delete("/api/audit", headers=gate_hdr).status_code == 403

    # Admin deletes single entry log
    assert client.delete(f"/api/entry/logs/{first_log_id}", headers=admin_hdr).status_code == 200
    assert db.scalar(select(func.count(EntryLog.id))) == 1

    # Admin deletes all entry logs
    clr = client.delete("/api/entry/logs", headers=admin_hdr)
    assert clr.status_code == 200
    assert db.scalar(select(func.count(EntryLog.id))) == 0

    # Student registration and USED pass MUST remain completely intact
    pass_obj = db.get(Pass, pass_db_id)
    assert pass_obj is not None
    assert pass_obj.status == PassStatus.USED.value
    # Re-scanning the pass MUST still be rejected as ALREADY_CHECKED_IN!
    re_scan = client.post("/api/entry/qr/verify", json={"qr_token": qr_token}, headers=gate_hdr)
    assert re_scan.status_code == 409
    assert re_scan.json()["result"] == "ALREADY_CHECKED_IN"

    # Admin deletes single audit log and then all audit logs
    audit_items = client.get("/api/audit", headers=admin_hdr).json()["items"]
    assert len(audit_items) >= 2
    assert client.delete(f"/api/audit/{audit_items[0]['id']}", headers=admin_hdr).status_code == 200
    assert client.delete("/api/audit", headers=admin_hdr).status_code == 200
    assert db.scalar(select(func.count(AuditLog.id))) == 0


def test_delete_checked_in_student_record_keeps_pass_used_and_is_admin_only(client, db, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])

    reg = _register(client, op_hdr, roll="26CHKD001").json()
    student_id = reg["student"]["id"]
    qr_token = reg["pass_info"]["qr_token"]
    pass_db_id = reg["pass_info"]["id"]

    # Cannot delete before student is checked in
    assert client.delete(f"/api/students/{student_id}/checked-in", headers=admin_hdr).status_code == 409

    # Check in student
    assert client.post("/api/entry/qr/verify", json={"qr_token": qr_token}, headers=gate_hdr).status_code == 200

    # Non-admins forbidden
    assert client.delete(f"/api/students/{student_id}/checked-in", headers=op_hdr).status_code == 403
    assert client.delete(f"/api/students/{student_id}/checked-in", headers=gate_hdr).status_code == 403

    # Admin deletes checked-in record (soft-hide)
    res = client.delete(f"/api/students/{student_id}/checked-in", headers=admin_hdr)
    assert res.status_code == 200
    assert res.json()["pass_status_preserved"] == "USED"

    # Hidden from admin & operator student listings
    assert client.get("/api/students", headers=admin_hdr).json()["total"] == 0
    assert client.get("/api/students", headers=op_hdr).json()["total"] == 0

    # Actual pass in DB remains USED and QR/Manual entry remain blocked!
    pass_obj = db.get(Pass, pass_db_id)
    assert pass_obj is not None
    assert pass_obj.status == PassStatus.USED.value
    assert client.post("/api/entry/qr/verify", json={"qr_token": qr_token}, headers=gate_hdr).status_code == 409
    assert client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": "26CHKD001", "id_card_confirmed": True},
        headers=gate_hdr,
    ).status_code == 409
    # Re-registering same roll number is still blocked
    assert _register(client, op_hdr, roll="26CHKD001").status_code == 409


def test_csv_export_includes_email_and_payment_mode(client, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])

    _register(client, op_hdr, roll="26CSV001", email="csv@college.edu", payment="Online")
    csv_res = client.get("/api/exports/students", headers=admin_hdr)
    assert csv_res.status_code == 200
    assert "Email" in csv_res.text
    assert "Payment Mode" in csv_res.text
    assert "csv@college.edu" in csv_res.text
    assert "Online" in csv_res.text


def test_admin_database_hard_delete_and_purge_hidden_allows_reregistration(client, db, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])

    # Register student 23C71A6208 and check in, then soft-hide
    r1 = _register(client, op_hdr, roll="23C71A6208", email="old@college.edu").json()
    assert client.post("/api/entry/qr/verify", json={"qr_token": r1["pass_info"]["qr_token"]}, headers=gate_hdr).status_code == 200
    assert client.delete(f"/api/students/{r1['student']['id']}/checked-in", headers=admin_hdr).status_code == 200

    # Register a second visible student
    r2 = _register(client, op_hdr, roll="23C71A6209", email="vis@college.edu").json()

    # Non-admins forbidden from database endpoints
    assert client.get("/api/database/students", headers=op_hdr).status_code == 403
    assert client.get("/api/database/students", headers=gate_hdr).status_code == 403
    assert client.delete("/api/database/students/by-roll/23C71A6208", headers=op_hdr).status_code == 403
    assert client.delete("/api/database/students/hidden/purge", headers=gate_hdr).status_code == 403

    # Admin sees BOTH hidden and visible records
    db_list = client.get("/api/database/students", headers=admin_hdr).json()
    assert db_list["total"] == 2
    assert db_list["visible_count"] == 1
    assert db_list["hidden_count"] == 1

    # Hard-delete by roll number frees 23C71A6208 for re-registration
    del_roll = client.delete("/api/database/students/by-roll/23c71a6208", headers=admin_hdr)
    assert del_roll.status_code == 200
    assert del_roll.json()["deleted"] is True
    assert del_roll.json()["deleted_passes"] == 1

    # Now re-registering 23C71A6208 succeeds!
    r1_new = _register(client, op_hdr, roll="23C71A6208", email="new@college.edu")
    assert r1_new.status_code == 201, r1_new.text

    # Soft-hide and test purge hidden endpoint
    client.post("/api/entry/qr/verify", json={"qr_token": r2["pass_info"]["qr_token"]}, headers=gate_hdr)
    client.delete(f"/api/students/{r2['student']['id']}/checked-in", headers=admin_hdr)
    purge = client.delete("/api/database/students/hidden/purge", headers=admin_hdr)
    assert purge.status_code == 200
    assert purge.json()["deleted_count"] == 1
    assert "23C71A6209" in purge.json()["roll_numbers"]

    # Hard-delete by student ID also works
    del_id = client.delete(f"/api/database/students/{r1_new.json()['student']['id']}", headers=admin_hdr)
    assert del_id.status_code == 200
    assert db.scalar(select(func.count(Student.id))) == 0
    assert db.scalar(select(func.count(Pass.id))) == 0
