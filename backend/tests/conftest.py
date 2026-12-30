from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# Ensure predictable test secrets
os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-freshwave-2026-pytest-suite-123456")
os.environ.setdefault("QR_TOKEN_PEPPER", "test-qr-pepper-for-freshwave-2026-pytest-suite-123456")
os.environ.setdefault("RATE_LIMIT_LOGIN_MAX", "100")
os.environ.setdefault("RATE_LIMIT_MANUAL_LOOKUP_MAX", "100")
os.environ.setdefault("RATE_LIMIT_VERIFY_MAX", "200")

from app.core.database import Base, get_db  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.services.settings_service import get_or_create_event_settings  # noqa: E402


@pytest.fixture()
def db_engine(tmp_path: Path):
    db_file = tmp_path / "test_freshwave.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 30},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _pragma(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA busy_timeout=10000")
        cur.close()

    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def session_factory(db_engine):
    return sessionmaker(bind=db_engine, autoflush=False, autocommit=False, expire_on_commit=False, class_=Session)


@pytest.fixture()
def db(session_factory) -> Generator[Session, None, None]:
    session = session_factory()
    get_or_create_event_settings(session)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(session_factory, db: Session) -> Generator[TestClient, None, None]:
    rate_limiter.reset()

    def _override_get_db():
        s = session_factory()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_users(db: Session) -> dict[str, dict[str, object]]:
    specs = [
        ("admin", "Admin User", "AdminPass!123", UserRole.ADMIN, True),
        ("operator1", "Operator One", "OperPass!123", UserRole.REGISTRATION_OPERATOR, True),
        ("operator2", "Operator Two", "OperPass!456", UserRole.REGISTRATION_OPERATOR, True),
        ("gate1", "Gate Staff One", "GatePass!123", UserRole.GATE_STAFF, True),
        ("gate2", "Gate Staff Two", "GatePass!456", UserRole.GATE_STAFF, True),
        ("inactive_op", "Inactive Operator", "InactPass!123", UserRole.REGISTRATION_OPERATOR, False),
    ]
    out: dict[str, dict[str, object]] = {}
    for username, full_name, pwd, role, active in specs:
        user = User(
            username=username,
            full_name=full_name,
            password_hash=hash_password(pwd),
            role=role.value,
            is_active=active,
        )
        db.add(user)
        db.flush()
        out[username] = {"id": user.id, "username": username, "password": pwd, "role": role.value}
    db.commit()
    return out


def auth_header(client: TestClient, username: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
