"""Bootstrap staff accounts securely via CLI or environment variables.

Usage examples:
  # Interactive mode (prompts for passwords securely without echoing)
  python scripts/create_initial_users.py --interactive

  # Environment-variable mode (for automated first-time setup)
  INITIAL_ADMIN_USERNAME=admin INITIAL_ADMIN_PASSWORD='StrongPassword!' \
  INITIAL_OPERATOR1_USERNAME=operator1 INITIAL_OPERATOR1_PASSWORD='...' \
  INITIAL_OPERATOR2_USERNAME=operator2 INITIAL_OPERATOR2_PASSWORD='...' \
  INITIAL_GATE_USERNAME=gate1 INITIAL_GATE_PASSWORD='...' \
  python scripts/create_initial_users.py
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

# Allow running from backend/ directory
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.services.settings_service import get_or_create_event_settings  # noqa: E402


def upsert_user(username: str, full_name: str, password: str, role: UserRole) -> None:
    norm = username.strip().lower()
    if len(password) < 8:
        raise ValueError(f"Password for '{norm}' must be at least 8 characters.")

    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.username == norm))
        if existing is not None:
            print(f"[SKIP] User '{norm}' ({existing.role}) already exists.")
            return
        user = User(
            username=norm,
            full_name=full_name,
            password_hash=hash_password(password),
            role=role.value,
            is_active=True,
        )
        db.add(user)
        db.commit()
        print(f"[CREATED] {role.value}: '{norm}' ({full_name})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create initial FreshWave 2026 accounts.")
    parser.add_argument("--interactive", action="store_true", help="Prompt interactively for account credentials.")
    args = parser.parse_args()

    # Ensure tables exist for SQLite local dev; Postgres should run Alembic first
    if str(engine.url).startswith("sqlite"):
        Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        get_or_create_event_settings(db)

    if args.interactive:
        print("=== FreshWave 2026 Account Bootstrap (Interactive) ===")
        username = input("Username: ").strip()
        full_name = input("Full Name: ").strip()
        print("Role options: 1=ADMIN, 2=REGISTRATION_OPERATOR, 3=GATE_STAFF")
        role_choice = input("Select role [1/2/3]: ").strip()
        role_map = {
            "1": UserRole.ADMIN,
            "2": UserRole.REGISTRATION_OPERATOR,
            "3": UserRole.GATE_STAFF,
        }
        if role_choice not in role_map:
            print("Invalid role choice.")
            sys.exit(1)
        password = getpass.getpass("Password (min 8 chars): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords do not match.")
            sys.exit(1)
        upsert_user(username, full_name, password, role_map[role_choice])
        return

    accounts = [
        ("INITIAL_ADMIN_USERNAME", "INITIAL_ADMIN_PASSWORD", "Event Administrator", UserRole.ADMIN),
        ("INITIAL_OPERATOR1_USERNAME", "INITIAL_OPERATOR1_PASSWORD", "Registration Operator 1", UserRole.REGISTRATION_OPERATOR),
        ("INITIAL_OPERATOR2_USERNAME", "INITIAL_OPERATOR2_PASSWORD", "Registration Operator 2", UserRole.REGISTRATION_OPERATOR),
        ("INITIAL_GATE_USERNAME", "INITIAL_GATE_PASSWORD", "Gate Staff 1", UserRole.GATE_STAFF),
    ]

    created_any = False
    for user_env, pass_env, display_name, role in accounts:
        username = os.getenv(user_env, "").strip()
        password = os.getenv(pass_env, "").strip()
        if username and password:
            upsert_user(username, display_name, password, role)
            created_any = True

    if not created_any:
        print("No account credentials supplied via environment variables.")
        print("Run with --interactive or set INITIAL_ADMIN_USERNAME and INITIAL_ADMIN_PASSWORD.")


if __name__ == "__main__":
    main()
