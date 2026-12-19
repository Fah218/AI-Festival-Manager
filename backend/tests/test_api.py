"""Focused FastAPI tests using isolated temporary SQLite databases."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.api.deps import get_db
from app.db.init_db import init_db
from app.db.seed import seed_database
from app.db.session import create_db_engine, create_session_factory, get_session
from app.main import app


@pytest.fixture()
def api_client(tmp_path: Path):
    """Provide a TestClient backed by an isolated, seeded temporary SQLite DB."""
    db_path = tmp_path / "api_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    session_factory = create_session_factory(test_engine)

    with get_session(session_factory) as seed_sess:
        seed_database(seed_sess)

    closed_flags: list[bool] = []

    def override_get_db():
        with get_session(session_factory) as session:
            orig_close = session.close

            def tracked_close() -> None:
                closed_flags.append(True)
                orig_close()

            session.close = tracked_close  # type: ignore[method-assign]
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, closed_flags
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def test_openapi_and_docs_available(api_client) -> None:
    client, _ = api_client
    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "Festival.AI API" in docs_res.text

    schema_res = client.get("/openapi.json")
    assert schema_res.status_code == 200
    paths = schema_res.json()["paths"]
    assert "/api/health" in paths
    assert "/api/festival" in paths
    assert "/api/events" in paths
    assert "/api/venues" in paths
    assert "/api/volunteers" in paths
    assert "/api/budget" in paths
    assert "/api/sponsors" in paths


def test_health_endpoint_ok_and_session_closed(api_client) -> None:
    client, closed_flags = api_client
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "connected"}
    assert len(closed_flags) == 1


def test_health_endpoint_detects_db_failure() -> None:
    class BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT 1", {}, Exception("db down"))

    def broken_get_db():
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_get_db
    try:
        with TestClient(app) as client:
            res = client.get("/api/health")
        assert res.status_code == 503
        assert res.json() == {"status": "error", "database": "disconnected"}
    finally:
        app.dependency_overrides.clear()


def test_festival_endpoint(api_client) -> None:
    client, _ = api_client
    res = client.get("/api/festival")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == "FEST-2026"
    assert data["name"] == "TECHPULSE & CULTURE FEST 2026"
    assert float(data["initial_budget"]) == 500000.0
    assert float(data["current_available_budget"]) == 500000.0
    assert data["total_attendees"] == 5000
    assert data["event_count"] == 30
    assert data["venue_count"] == 10
    assert data["volunteer_count"] == 50


def test_events_endpoints_and_404(api_client) -> None:
    client, closed_flags = api_client
    res = client.get("/api/events")
    assert res.status_code == 200
    events = res.json()
    assert len(events) == 30
    assert events[0]["id"] == "E01"
    assert events[0]["status"] == "Completed"

    filtered = client.get("/api/events?status=Completed&category=Keynote")
    assert filtered.status_code == 200
    assert [e["id"] for e in filtered.json()] == ["E01"]

    single = client.get("/api/events/E10")
    assert single.status_code == 200
    assert single.json()["duration_minutes"] == 90

    missing = client.get("/api/events/E999")
    assert missing.status_code == 404
    # Every request including 404 must close its DB session
    assert len(closed_flags) == 4


def test_venues_endpoints_and_404(api_client) -> None:
    client, _ = api_client
    res = client.get("/api/venues")
    assert res.status_code == 200
    venues = res.json()
    assert len(venues) == 10

    single = client.get("/api/venues/V1")
    assert single.status_code == 200
    assert single.json()["name"] == "Main Auditorium"
    assert single.json()["capacity"] == 1500

    missing = client.get("/api/venues/V999")
    assert missing.status_code == 404


def test_volunteers_endpoints_omit_phone_and_handle_404(api_client) -> None:
    client, _ = api_client
    res = client.get("/api/volunteers")
    assert res.status_code == 200
    volunteers = res.json()
    assert len(volunteers) == 50
    assert "phone" not in volunteers[0]

    single = client.get("/api/volunteers/VOL-01")
    assert single.status_code == 200
    assert single.json()["id"] == "VOL-01"
    assert "phone" not in single.json()

    missing = client.get("/api/volunteers/VOL-999")
    assert missing.status_code == 404


def test_budget_and_sponsors_endpoints(api_client) -> None:
    client, _ = api_client
    budget_res = client.get("/api/budget")
    assert budget_res.status_code == 200
    budget = budget_res.json()
    assert len(budget) == 6
    assert sum(float(b["allocated"]) for b in budget) == 500000.0
    assert sum(float(b["actual_spent"]) for b in budget) == 359000.0

    sponsors_res = client.get("/api/sponsors")
    assert sponsors_res.status_code == 200
    sponsors = sponsors_res.json()
    assert len(sponsors) == 3
    assert sum(float(s["contribution"]) for s in sponsors) == 275000.0


def test_festival_current_available_budget_tracks_crises(api_client) -> None:
    client, _ = api_client
    # 1. Initial available budget is 500,000 (359,000 actuals not deducted; 275,000 sponsors not added)
    assert float(client.get("/api/festival").json()["current_available_budget"]) == 500000.0

    # 2. S2 withdraws 75,000 -> 425,000
    r1 = client.post(
        "/api/crises",
        json={"crisis_type": "SponsorWithdrawal", "description": "S2 withdrew", "affected_sponsor_id": "S2"},
    )
    assert r1.status_code == 200
    assert float(client.get("/api/festival").json()["current_available_budget"]) == 425000.0

    # 3. S3 withdraws 50,000 -> 375,000
    r2 = client.post(
        "/api/crises",
        json={"crisis_type": "SponsorWithdrawal", "description": "S3 withdrew", "affected_sponsor_id": "S3"},
    )
    assert r2.status_code == 200
    assert float(client.get("/api/festival").json()["current_available_budget"]) == 375000.0

    # 4. Explicit BudgetReduction -> 350,000
    r3 = client.post(
        "/api/crises",
        json={"crisis_type": "BudgetReduction", "description": "Cut to 3.5L", "revised_budget": 350000},
    )
    assert r3.status_code == 200
    assert float(client.get("/api/festival").json()["current_available_budget"]) == 350000.0

    # 5. S1 withdraws 150,000 -> 200,000
    r4 = client.post(
        "/api/crises",
        json={"crisis_type": "SponsorWithdrawal", "description": "S1 withdrew", "affected_sponsor_id": "S1"},
    )
    assert r4.status_code == 200
    assert float(client.get("/api/festival").json()["current_available_budget"]) == 200000.0
