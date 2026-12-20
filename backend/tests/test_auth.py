"""Focused regression tests for student authentication and festival API coexistence."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.db.init_db import init_db
from app.db.seed import seed_database
from app.db.session import create_db_engine, create_session_factory, get_session
from app.main import app
from app.models.student import Student


@pytest.fixture()
def auth_client(tmp_path: Path):
    db_path = tmp_path / "auth_e2e.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    session_factory = create_session_factory(test_engine)
    with get_session(session_factory) as s:
        seed_database(s)

    def override_get_db():
        with get_session(session_factory) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, session_factory
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def test_student_signup_login_duplicate_and_invalid_credentials(auth_client) -> None:
    client, session_factory = auth_client

    # Signup
    signup_res = client.post(
        "/api/auth/signup",
        json={
            "name": "Aarav Student",
            "email": "Aarav@College.edu",
            "roll_no": "CS2026-01",
            "password": "secret-password",
        },
    )
    assert signup_res.status_code == 201
    data = signup_res.json()
    assert data["student"]["email"] == "aarav@college.edu"
    assert data["token"]

    # Password must be hashed in DB, never stored in plaintext
    with get_session(session_factory) as s:
        student = s.get(Student, data["student"]["id"])
        assert student is not None
        assert student.password_hash != "secret-password"
        assert "$" in student.password_hash

    # Duplicate email -> 409
    dup_res = client.post(
        "/api/auth/signup",
        json={
            "name": "Duplicate",
            "email": "aarav@college.edu",
            "roll_no": "CS2026-02",
            "password": "another-password",
        },
    )
    assert dup_res.status_code == 409

    # Valid login -> 200
    login_ok = client.post(
        "/api/auth/login",
        json={"email": "aarav@college.edu", "password": "secret-password"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["student"]["roll_no"] == "CS2026-01"

    # Invalid password -> 401
    login_bad = client.post(
        "/api/auth/login",
        json={"email": "aarav@college.edu", "password": "wrong-password"},
    )
    assert login_bad.status_code == 401


def test_venue_closure_e2e_with_auth_enabled(auth_client) -> None:
    client, _ = auth_client
    # Confirm VenueClosure works cleanly alongside auth routes on the same DB
    res = client.post(
        "/api/crises",
        json={
            "crisis_type": "VenueClosure",
            "description": "Closed Innovation Lab 101 (V3) from Venue Management",
            "affected_venue_ids": ["V3"],
            "budget_policy": "INITIAL_BUDGET",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["overall_status"] == "RESOLVED"
    assert body["validation_passed"] is True
    assert body["new_version_number"] == 2

    venues = {v["id"]: v for v in client.get("/api/venues").json()}
    assert venues["V3"]["status"] == "Closed"
