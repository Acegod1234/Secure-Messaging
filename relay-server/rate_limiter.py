import time
import threading
import logging
from collections import defaultdict, deque
from typing import Dict, Deque

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Sliding window rate limiter using a deque per IP address.
    
    Algorithm: For each IP, maintain a deque of request timestamps.
    On each request, remove timestamps older than the window, then check count.
    
    Time complexity: O(k) per request where k = requests in window (bounded by max_requests)
    Space complexity: O(n * max_requests) where n = unique IPs
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self._max_requests = max_requests
        self._window = window_seconds
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        logger.info(f"RateLimiter: {max_requests} requests per {window_seconds}s window")

    def is_allowed(self, identifier: str) -> bool:
        """
        Check if a request from identifier (IP or user_id) is within rate limit.
        Returns True if allowed, False if rate limit exceeded.
        """
        now = time.time()
        window_start = now - self._window

        with self._lock:
            bucket = self._buckets[identifier]

            # Remove timestamps outside the sliding window
            while bucket and bucket[0] < window_start:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                logger.warning(f"Rate limit exceeded for {identifier}: {len(bucket)} requests in window")
                return False

            bucket.append(now)
            return True

    def get_request_count(self, identifier: str) -> int:
        """Return current request count for an identifier. Used in testing."""
        now = time.time()
        window_start = now - self._window
        with self._lock:
            bucket = self._buckets[identifier]
            return sum(1 for t in bucket if t >= window_start)

    def reset(self, identifier: str):
        """Reset rate limit for an identifier. Used in testing."""
        with self._lock:
            self._buckets[identifier] = deque()
