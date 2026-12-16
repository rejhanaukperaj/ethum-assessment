# ETHUM — Dev Intern Technical Assessment

**Candidate:** Reyhana Ukperaj

This repository contains solutions for all four tasks in the Dev Intern (Automation & AI) technical assessment.

## Project structure

```text
ethum-assessment/
├── task1/
│   ├── solution.py
│   ├── test_solution.py
│   └── __init__.py
├── task2/
│   ├── solution.py
│   ├── test_solution.py
│   └── __init__.py
├── task3/
│   ├── pipeline.py
│   ├── test_pipeline.py
│   ├── contacts.csv
│   └── __init__.py
├── task4/
│   ├── main.py
│   ├── test_main.py
│   └── __init__.py
├── requirements.txt
└── README.md
```

## Requirements and setup

- Python 3.12 or newer
- pip
- Virtual environment recommended

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run all tests from the repository root:

```bash
python -m pytest -v
```

## Task 1 — Word reconstruction

**Location:** `task1/`

Reconstructs a unique word from pairwise character-order constraints.

The solution builds a directed graph in which each character is a vertex and each rule represents a directed edge.

It validates:
- Contradictory ordering constraints.
- Multiple predecessors or successors.
- Cycles.
- Disconnected sequences.
- Invalid input and duplicate rules.

The algorithm uses graph traversal and adjacency mappings.

**Time complexity:** O(V + E), where V is the number of distinct characters and E is the number of rules. Since each character has at most one predecessor and successor in a valid solution, this is O(n) in the input size.

Run tests:

```bash
python -m pytest task1 -v
```

## Task 2 — Sliding-window rate limiter

**Location:** `task2/`

Implements two functions:

- `rejected(timestamps, N, W)`
- `rejected_per_client(requests, N, W)`

The implementation uses deques to maintain accepted requests within the sliding time window.

Rejected requests do not count toward the limit. The per-client implementation maintains independent request windows for each client.

**Time complexity:** O(n) amortized, because each accepted timestamp is added to and removed from its deque at most once.

**Scaling to multiple servers:** A local in-memory deque works only within one process. In a multi-server deployment, request timestamps and counters should be stored in a shared system such as Redis. Atomic operations or Lua scripts can ensure that concurrent servers enforce the same rate limit consistently.

Run tests:

```bash
python -m pytest task2 -v
```

## Task 3 — Contact CSV processing pipeline

**Location:** `task3/`

Run the pipeline:

```bash
python task3/pipeline.py task3/contacts.csv
```

The program generates:

- `clean.csv`
- `rejected.csv`

The cleaning pipeline:
- Trims whitespace.
- Converts email addresses to lowercase.
- Normalizes names to title case.
- Validates email addresses and dates.
- Rejects missing emails, invalid emails and invalid dates.
- Removes duplicate contacts using email as the unique key.
- Keeps the latest record and fills empty newer fields using older values.
- Extracts the email domain.

The clean output contains:

`full_name,email,domain,company,updated_at`

The rejected output contains:

`id,reason`

**Handling a 5 GB CSV file:** A production implementation should use chunked or streaming CSV reading rather than loading the entire file into memory. Validated records can be written incrementally to disk or staged in a database. Deduplication can use a disk-backed database with an indexed email key, allowing the process to handle datasets larger than available RAM.

Run tests:

```bash
python -m pytest task3 -v
```

## Task 4 — Event ingestion API

**Location:** `task4/`

Built using FastAPI, SQLite, Pydantic and httpx.

Start the API from the repository root:

```bash
uvicorn task4.main:app --reload
```

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/events` | Accept and store an event |
| GET | `/events/{event_id}` | Retrieve an event |
| GET | `/stats` | Return event delivery statistics |

### Example request

```json
{
  "idempotency_key": "event-001",
  "payload": {
    "message": "Hello",
    "source": "assessment"
  }
}
```

### Event processing

- Events are stored persistently in SQLite.
- A unique idempotency key prevents duplicate event creation.
- A background worker retrieves pending events.
- Events are forwarded to `https://httpbin.org/status/200`.
- Failed forwarding attempts are retried up to five times.
- Retry delays use exponential backoff with random jitter.
- Attempt counts and the last error are stored in SQLite.
- Pending events can be picked up again after application restart.

The current background worker is designed for a single application process.

### Production improvements

1. **Distributed processing:** Use a durable job queue such as Redis-backed workers or RabbitMQ, with atomic job claiming and multiple worker instances.
2. **Monitoring and observability:** Add structured logs, metrics, distributed tracing and alerts for failed or delayed events.
3. **Delivery reliability and security:** Add authentication, request signing, dead-letter handling, configurable timeouts, and stronger delivery guarantees with downstream idempotency.

Run tests:

```bash
python -m pytest task4 -v
```

## Test results

The complete test suite currently contains 51 tests:

| Task | Tests |
|---|---:|
| Task 1 | 13 |
| Task 2 | 14 |
| Task 3 | 13 |
| Task 4 | 11 |
| **Total** | **51** |

Run the complete suite:

```bash
python -m pytest -v
```

All 51 tests passed during the latest local verification.