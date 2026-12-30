from __future__ import annotations

from tests.conftest import auth_header


def test_admin_analytics_exports_settings_and_audit(client, seeded_users):
    admin_hdr = auth_header(client, "admin", seeded_users["admin"]["password"])
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])

    # Update event settings
    upd = client.put(
        "/api/settings",
        json={
            "event_name": "FRESHWAVE 2026 X",
            "tagline": "THE ULTIMATE NIGHT",
            "event_date": "2026-12-31 19:00",
            "college_name": "Tech University",
            "venue": "Grand Arena",
            "pass_category": "VIP FRESHERS",
            "registration_capacity": 100,
            "registration_enabled": True,
        },
        headers=admin_hdr,
    )
    assert upd.status_code == 200
    assert upd.json()["venue"] == "Grand Arena"

    # Register 2 students and check in 1 via QR, 1 via Manual
    s1 = client.post(
        "/api/students",
        json={
            "full_name": "Student QR",
            "email": "qr@college.edu",
            "roll_number": "26ANA001",
            "mobile_number": "9876543210",
            "branch": "CSE",
            "academic_year": "1st Year",
            "payment_mode": "Cash",
        },
        headers=op_hdr,
    ).json()
    s2 = client.post(
        "/api/students",
        json={
            "full_name": "Student Manual",
            "email": "manual@college.edu",
            "roll_number": "26ANA002",
            "mobile_number": "9876543211",
            "branch": "ECE",
            "academic_year": "2nd Year",
            "payment_mode": "Online",
        },
        headers=op_hdr,
    ).json()

    assert client.post("/api/entry/qr/verify", json={"qr_token": s1["pass_info"]["qr_token"]}, headers=gate_hdr).status_code == 200
    assert client.post(
        "/api/entry/manual/confirm",
        json={"roll_number": s2["student"]["roll_number"], "id_card_confirmed": True},
        headers=gate_hdr,
    ).status_code == 200

    # Analytics distinguishes QR vs Manual check-ins
    analytics = client.get("/api/analytics/dashboard", headers=admin_hdr)
    assert analytics.status_code == 200
    a = analytics.json()
    assert a["total_registrations"] == 2
    assert a["total_checked_in"] == 2
    assert a["pending_entries"] == 0
    assert a["qr_check_ins"] == 1
    assert a["manual_check_ins"] == 1

    # Exports return CSV
    st_csv = client.get("/api/exports/students", headers=admin_hdr)
    assert st_csv.status_code == 200
    assert "text/csv" in st_csv.headers["content-type"]
    assert "Student QR" in st_csv.text
    assert "MANUAL_ROLL_NUMBER" in st_csv.text

    log_csv = client.get("/api/exports/entry-logs", headers=admin_hdr)
    assert log_csv.status_code == 200
    assert "QR_SCAN" in log_csv.text
    assert "MANUAL_ROLL_NUMBER" in log_csv.text

    # Audit trail has recorded actions
    audit = client.get("/api/audit", headers=admin_hdr)
    assert audit.status_code == 200
    actions = {item["action"] for item in audit.json()["items"]}
    assert "EVENT_SETTINGS_UPDATED" in actions
    assert "STUDENT_REGISTERED" in actions
    assert "ENTRY_APPROVED_QR" in actions
    assert "ENTRY_APPROVED_MANUAL" in actions
