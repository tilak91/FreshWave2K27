from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from tests.conftest import auth_header


def test_concurrent_duplicate_registration_allows_only_one(client, seeded_users):
    op1 = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    op2 = auth_header(client, "operator2", seeded_users["operator2"]["password"])

    def submit(hdr, name):
        return client.post(
            "/api/students",
            json={
                "full_name": name,
                "email": "concurrent@college.edu",
                "roll_number": "26CONC001",
                "mobile_number": "9876543210",
                "branch": "CSE",
                "academic_year": "1st Year",
                "payment_mode": "Cash",
            },
            headers=hdr,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(submit, op1, "Concurrent One")
        f2 = pool.submit(submit, op2, "Concurrent Two")
        codes = sorted([f1.result(), f2.result()])

    assert codes == [201, 409]


def test_concurrent_qr_scans_allow_only_one_approval(client, seeded_users):
    op_hdr = auth_header(client, "operator1", seeded_users["operator1"]["password"])
    g1 = auth_header(client, "gate1", seeded_users["gate1"]["password"])
    g2 = auth_header(client, "gate2", seeded_users["gate2"]["password"])

    reg = client.post(
        "/api/students",
        json={
            "full_name": "Race Student",
            "email": "race@college.edu",
            "roll_number": "26RACE001",
            "mobile_number": "9876543210",
            "branch": "IT",
            "academic_year": "1st Year",
            "payment_mode": "Online",
        },
        headers=op_hdr,
    )
    assert reg.status_code == 201
    token = reg.json()["pass_info"]["qr_token"]

    def scan(hdr):
        return client.post("/api/entry/qr/verify", json={"qr_token": token}, headers=hdr).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(scan, g1)
        f2 = pool.submit(scan, g2)
        codes = sorted([f1.result(), f2.result()])

    assert codes == [200, 409]
