
import asyncio
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

import task4.main as main


@pytest.fixture
def database(tmp_path, monkeypatch):
    """Give each test its own temporary SQLite database."""
    monkeypatch.setattr(
        main,
        "DATABASE_PATH",
        tmp_path / "test_events.db",
    )
    main.initialize_database()


@pytest.fixture
def client(database, monkeypatch):
    """Start the API without running the real background worker."""

    async def idle_worker():
        await asyncio.Event().wait()

    monkeypatch.setattr(
        main,
        "process_pending_events",
        idle_worker,
    )

    with TestClient(main.app) as test_client:
        yield test_client


def insert_test_event(idempotency_key="test-key"):
    """Insert an event directly into the database for worker tests."""

    event_id = "test-event-id"
    now = main.current_timestamp()

    with main.get_connection() as connection:
        connection.execute(
            """
            INSERT INTO events (
                id, idempotency_key, payload,
                status, attempts, created_at, updated_at
            )
            VALUES (?, ?, ?, 'pending', 0, ?, ?)
            """,
            (
                event_id,
                idempotency_key,
                json.dumps({"message": "Hello"}),
                now,
                now,
            ),
        )

    return event_id


# ---------- API tests ----------

def test_create_event(client):
    response = client.post(
        "/events",
        json={
            "idempotency_key": "key-1",
            "payload": {"message": "Hello"},
        },
    )

    assert response.status_code == 202

    data = response.json()

    assert data["idempotency_key"] == "key-1"
    assert data["payload"] == {"message": "Hello"}
    assert data["status"] == "pending"
    assert data["duplicate"] is False


def test_duplicate_event_returns_existing_event(client):
    request_data = {
        "idempotency_key": "duplicate-key",
        "payload": {"message": "Hello"},
    }

    first = client.post("/events", json=request_data)
    second = client.post("/events", json=request_data)

    assert first.status_code == 202
    assert second.status_code == 202

    assert first.json()["id"] == second.json()["id"]
    assert second.json()["duplicate"] is True


def test_concurrent_duplicate_requests(client):
    request_data = {
        "idempotency_key": "concurrent-key",
        "payload": {"message": "Concurrent"},
    }

    def submit_request():
        return client.post("/events", json=request_data)

    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(
            executor.map(
                lambda _: submit_request(),
                range(5),
            )
        )

    assert all(response.status_code == 202 for response in responses)

    event_ids = {
        response.json()["id"]
        for response in responses
    }

    assert len(event_ids) == 1


def test_get_event(client):
    created = client.post(
        "/events",
        json={
            "idempotency_key": "get-key",
            "payload": {"message": "Find me"},
        },
    )

    event_id = created.json()["id"]

    response = client.get(f"/events/{event_id}")

    assert response.status_code == 200
    assert response.json()["id"] == event_id
    assert response.json()["payload"] == {"message": "Find me"}


def test_get_missing_event_returns_404(client):
    response = client.get("/events/nonexistent")

    assert response.status_code == 404


def test_stats(client):
    client.post(
        "/events",
        json={
            "idempotency_key": "stats-key",
            "payload": {"message": "Stats"},
        },
    )

    response = client.get("/stats")

    assert response.status_code == 200
    assert response.json()["pending"] == 1
    assert response.json()["total"] == 1


def test_invalid_request_returns_422(client):
    response = client.post(
        "/events",
        json={
            "idempotency_key": "",
            "payload": {"message": "Invalid"},
        },
    )

    assert response.status_code == 422


# ---------- Background worker tests ----------

@pytest.mark.asyncio
async def test_successful_forwarding(database, monkeypatch):
    event_id = insert_test_event()

    async def successful_forward(event):
        return None

    monkeypatch.setattr(
        main,
        "forward_event",
        successful_forward,
    )

    await main.process_event({"id": event_id})

    event = main.get_event(event_id)

    assert event["status"] == "forwarded"
    assert event["attempts"] == 1
    assert event["last_error"] is None


@pytest.mark.asyncio
async def test_failed_forwarding_retries(database, monkeypatch):
    event_id = insert_test_event()

    async def failed_forward(event):
        raise RuntimeError("Service unavailable")

    async def no_wait(delay):
        return None

    monkeypatch.setattr(
        main,
        "forward_event",
        failed_forward,
    )
    monkeypatch.setattr(
        main.asyncio,
        "sleep",
        no_wait,
    )

    for _ in range(5):
        await main.process_event({"id": event_id})

    event = main.get_event(event_id)

    assert event["status"] == "failed"
    assert event["attempts"] == 5
    assert "Service unavailable" in event["last_error"]


@pytest.mark.asyncio
async def test_retry_keeps_event_pending_before_final_attempt(
    database,
    monkeypatch,
):
    event_id = insert_test_event()

    async def failed_forward(event):
        raise RuntimeError("Temporary failure")

    async def no_wait(delay):
        return None

    monkeypatch.setattr(
        main,
        "forward_event",
        failed_forward,
    )
    monkeypatch.setattr(
        main.asyncio,
        "sleep",
        no_wait,
    )

    await main.process_event({"id": event_id})

    event = main.get_event(event_id)

    assert event["status"] == "pending"
    assert event["attempts"] == 1
    assert event["last_error"] == "Temporary failure"


# ---------- Persistence test ----------

def test_pending_event_survives_database_reinitialization(database):
    event_id = insert_test_event()

    main.initialize_database()

    event = main.get_event(event_id)

    assert event is not None
    assert event["status"] == "pending"
    assert event["payload"] == {"message": "Hello"}
