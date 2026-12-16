
from collections import deque


# Part A: Shared API rate limiter
def rejected(timestamps, N, W):
    accepted = deque()
    rejected_indices = []

    for index, timestamp in enumerate(timestamps):
        # Remove accepted requests outside the time window.
        while accepted and accepted[0] <= timestamp - W:
            accepted.popleft()

        # Reject if the limit has already been reached.
        if len(accepted) >= N:
            rejected_indices.append(index)
        else:
            accepted.append(timestamp)

    return rejected_indices


# Part B: Per-client API rate limiter
def rejected_per_client(requests, N, W):
    client_requests = {}
    rejected_indices = []

    for index, (client_id, timestamp) in enumerate(requests):
        # Each client has an independent queue.
        if client_id not in client_requests:
            client_requests[client_id] = deque()

        accepted = client_requests[client_id]

        # Remove accepted requests outside the time window.
        while accepted and accepted[0] <= timestamp - W:
            accepted.popleft()

        # Apply the limit for this client.
        if len(accepted) >= N:
            rejected_indices.append(index)
        else:
            accepted.append(timestamp)

    return rejected_indices
