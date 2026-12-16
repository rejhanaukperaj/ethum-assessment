
from task2.solution import rejected, rejected_per_client

# ==========================================
# PART A: Shared API rate limiter tests
# ==========================================

# Official assessment examples

def test_first_assessment_example():
    timestamps = [1, 1, 1, 2, 3, 4, 5, 6]
    assert rejected(timestamps, N=3, W=3) == [3, 4]


def test_second_assessment_example():
    timestamps = [10, 11, 12, 13, 14, 20]
    assert rejected(timestamps, N=2, W=5) == [2, 3, 4]


# General behavior

def test_all_requests_accepted():
    assert rejected([1, 2, 3], N=3, W=5) == []


def test_all_requests_rejected_after_limit():
    assert rejected([1, 1, 1, 1], N=2, W=5) == [2, 3]


def test_expired_requests():
    assert rejected([1, 2, 4], N=2, W=3) == []


def test_rejected_requests_do_not_count():
    assert rejected([1, 1, 1, 2, 4], N=2, W=3) == [2, 3]


def test_zero_limit():
    assert rejected([1, 2, 3], N=0, W=5) == [0, 1, 2]


def test_empty_timestamps():
    assert rejected([], N=3, W=5) == []


# ==========================================
# PART B: Per-client rate limiter tests
# ==========================================

def test_assessment_per_client_example():
    requests = [
        ("a", 1), ("b", 1), ("a", 2),
        ("a", 3), ("b", 3), ("a", 7)
    ]
    assert rejected_per_client(requests, N=2, W=5) == [3]


def test_clients_have_independent_limits():
    requests = [
        ("a", 1), ("a", 2),
        ("b", 1), ("b", 2)
    ]
    assert rejected_per_client(requests, N=2, W=5) == []


def test_multiple_clients_rejected():
    requests = [
        ("a", 1), ("a", 2), ("a", 3),
        ("b", 1), ("b", 2), ("b", 3)
    ]
    assert rejected_per_client(requests, N=2, W=5) == [2, 5]


def test_per_client_expired_requests():
    requests = [("a", 1), ("a", 2), ("a", 4)]
    assert rejected_per_client(requests, N=2, W=3) == []


def test_empty_client_requests():
    assert rejected_per_client([], N=2, W=5) == []


def test_zero_limit_per_client():
    requests = [("a", 1), ("b", 2)]
    assert rejected_per_client(requests, N=0, W=5) == [0, 1]
