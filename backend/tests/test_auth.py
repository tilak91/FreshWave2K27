from __future__ import annotations

from tests.conftest import auth_header


def test_successful_login_and_me(client, seeded_users):
    res = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": seeded_users["admin"]["password"]},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "admin"
    assert body["user"]["role"] == "ADMIN"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["username"] == "admin"


def test_incorrect_password_rejected(client, seeded_users):
    res = client.post("/api/auth/login", json={"username": "admin", "password": "WrongPassword!"})
    assert res.status_code == 401
    assert res.json()["code"] == "INVALID_CREDENTIALS"


def test_inactive_account_blocked(client, seeded_users):
    res = client.post(
        "/api/auth/login",
        json={"username": "inactive_op", "password": seeded_users["inactive_op"]["password"]},
    )
    assert res.status_code == 403
    assert res.json()["code"] == "ACCOUNT_INACTIVE"


def test_unauthorized_access_rejected(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/students").status_code == 401
    assert client.get("/api/users").status_code == 401
    assert client.get("/api/analytics/dashboard").status_code == 401


def test_role_restrictions(client, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    gate_hdr = auth_header(client, "gate1", seeded_users["gate1"]["password"])

    # Operator cannot access admin-only endpoints
    assert client.get("/api/users", headers=op_hdr).status_code == 403
    assert client.get("/api/settings", headers=op_hdr).status_code == 403
    assert client.get("/api/analytics/dashboard", headers=op_hdr).status_code == 403
    assert client.get("/api/exports/students", headers=op_hdr).status_code == 403
    assert client.post("/api/entry/qr/verify", json={"qr_token": "FW26-fake"}, headers=op_hdr).status_code == 403

    # Gate staff cannot register students, list students, edit students, manage staff, or view admin analytics
    assert (
        client.post(
            "/api/students",
            json={
                "full_name": "Blocked Student",
                "email": "blocked@college.edu",
                "roll_number": "26CSE999",
                "mobile_number": "9876543210",
                "branch": "CSE",
                "academic_year": "1st Year",
                "payment_mode": "Cash",
            },
            headers=gate_hdr,
        ).status_code
        == 403
    )
    assert client.get("/api/students", headers=gate_hdr).status_code == 403
    assert client.patch("/api/students/1", json={"full_name": "Hacked"}, headers=gate_hdr).status_code == 403
    assert client.get("/api/users", headers=gate_hdr).status_code == 403
    assert client.get("/api/analytics/dashboard", headers=gate_hdr).status_code == 403
