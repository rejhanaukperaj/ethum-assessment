
import asyncio
import json
import logging
import random
import sqlite3
import uuid

from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field


# ---------- Configuration ----------

DATABASE_PATH = Path(__file__).parent / "events.db"

HTTPBIN_URL = "https://httpbin.org/status/200"

MAX_ATTEMPTS = 5
WORKER_POLL_INTERVAL = 1

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------- Database ----------

@contextmanager
def get_connection():
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
    )
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with get_connection() as connection:
        connection.execute("PRAGMA journal_mode=WAL")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                idempotency_key TEXT UNIQUE NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_status
            ON events(status)
        """)


# ---------- Request model ----------

class EventRequest(BaseModel):
    idempotency_key: str = Field(
        min_length=1,
        max_length=255,
    )

    payload: dict[str, Any]


# ---------- Helpers ----------

def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def get_event(event_id: str):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM events WHERE id = ?",
            (event_id,),
        ).fetchone()

    if row is None:
        return None

    event = dict(row)
    event["payload"] = json.loads(event["payload"])

    return event


# ---------- Background forwarding ----------

async def forward_event(event):
    """Forward an event to the external HTTP service."""

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            HTTPBIN_URL,
            json=event["payload"],
        )

        response.raise_for_status()


async def process_event(event):
    """Attempt to forward one pending event."""

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT * FROM events
            WHERE id = ? AND status = 'pending'
            """,
            (event["id"],),
        ).fetchone()

        if row is None:
            return

        attempt_number = row["attempts"] + 1

        connection.execute(
            """
            UPDATE events
            SET attempts = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                attempt_number,
                current_timestamp(),
                event["id"],
            ),
        )

        event_data = dict(row)
        event_data["payload"] = json.loads(
            event_data["payload"]
        )

    try:
        await forward_event(event_data)

        with get_connection() as connection:
            connection.execute(
                """
                UPDATE events
                SET status = 'forwarded',
                    last_error = NULL,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    current_timestamp(),
                    event["id"],
                ),
            )

        logger.info(
            "Event %s forwarded successfully.",
            event["id"],
        )

    except Exception as error:
        new_status = (
            "failed"
            if attempt_number >= MAX_ATTEMPTS
            else "pending"
        )

        with get_connection() as connection:
            connection.execute(
                """
                UPDATE events
                SET status = ?,
                    last_error = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    new_status,
                    str(error),
                    current_timestamp(),
                    event["id"],
                ),
            )

        logger.warning(
            "Event %s failed on attempt %s: %s",
            event["id"],
            attempt_number,
            error,
        )

        if new_status == "pending":
            base_delay = min(
                2 ** (attempt_number - 1),
                30,
            )

            delay = base_delay + random.uniform(0, 1)

            await asyncio.sleep(delay)


async def process_pending_events():
    """Continuously process pending events from SQLite."""

    while True:
        try:
            with get_connection() as connection:
                row = connection.execute(
                    """
                    SELECT * FROM events
                    WHERE status = 'pending'
                      AND attempts < ?
                    ORDER BY created_at
                    LIMIT 1
                    """,
                    (MAX_ATTEMPTS,),
                ).fetchone()

            if row is None:
                await asyncio.sleep(WORKER_POLL_INTERVAL)
                continue

            await process_event(dict(row))

        except asyncio.CancelledError:
            raise

        except Exception:
            logger.exception(
                "Unexpected error in background worker."
            )
            await asyncio.sleep(WORKER_POLL_INTERVAL)


# ---------- Application lifecycle ----------

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()

    worker_task = asyncio.create_task(
        process_pending_events()
    )

    try:
        yield

    finally:
        worker_task.cancel()

        try:
            await worker_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Event Ingestion API",
    description="An API for storing and forwarding events.",
    lifespan=lifespan,
)


# ---------- API endpoints ----------

@app.post(
    "/events",
    status_code=status.HTTP_202_ACCEPTED,
)
def create_event(request: EventRequest):

    if not request.idempotency_key.strip():
        raise HTTPException(
            status_code=422,
            detail="Idempotency key cannot be empty.",
        )

    now = current_timestamp()
    event_id = str(uuid.uuid4())

    payload_json = json.dumps(request.payload)

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO events (
                    id,
                    idempotency_key,
                    payload,
                    status,
                    attempts,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, 'pending', 0, ?, ?)
                """,
                (
                    event_id,
                    request.idempotency_key,
                    payload_json,
                    now,
                    now,
                ),
            )

    except sqlite3.IntegrityError:

        with get_connection() as connection:
            existing = connection.execute(
                """
                SELECT * FROM events
                WHERE idempotency_key = ?
                """,
                (request.idempotency_key,),
            ).fetchone()

        if existing is None:
            raise HTTPException(
                status_code=409,
                detail="Could not create event.",
            )

        event = dict(existing)
        event["payload"] = json.loads(
            event["payload"]
        )
        event["duplicate"] = True

        return event

    return {
        "id": event_id,
        "idempotency_key": request.idempotency_key,
        "payload": request.payload,
        "status": "pending",
        "attempts": 0,
        "duplicate": False,
    }


@app.get("/events/{event_id}")
def read_event(event_id: str):

    event = get_event(event_id)

    if event is None:
        raise HTTPException(
            status_code=404,
            detail="Event not found.",
        )

    return event


@app.get("/stats")
def get_stats():

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT status, COUNT(*) AS count
            FROM events
            GROUP BY status
            """
        ).fetchall()

    counts = {
        "pending": 0,
        "forwarded": 0,
        "failed": 0,
    }

    for row in rows:
        counts[row["status"]] = row["count"]

    counts["total"] = sum(counts.values())

    return counts
