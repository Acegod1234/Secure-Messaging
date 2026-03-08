"""Unit tests for RateLimiter."""
import pytest
import time
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from relay_server.rate_limiter import RateLimiter


class TestRateLimiter:
    def setup_method(self):
        self.limiter = RateLimiter(max_requests=5, window_seconds=10)

    def test_first_request_allowed(self):
        assert self.limiter.is_allowed("ip-1") is True

    def test_requests_within_limit_allowed(self):
        for _ in range(5):
            assert self.limiter.is_allowed("ip-2") is True

    def test_request_over_limit_blocked(self):
        for _ in range(5):
            self.limiter.is_allowed("ip-3")
        assert self.limiter.is_allowed("ip-3") is False

    def test_different_ips_independent(self):
        for _ in range(5):
            self.limiter.is_allowed("ip-a")
        # ip-b should not be affected
        assert self.limiter.is_allowed("ip-b") is True

    def test_get_request_count(self):
        self.limiter.is_allowed("ip-count")
        self.limiter.is_allowed("ip-count")
        assert self.limiter.get_request_count("ip-count") == 2

    def test_reset_clears_limit(self):
        for _ in range(5):
            self.limiter.is_allowed("ip-reset")
        self.limiter.reset("ip-reset")
        assert self.limiter.is_allowed("ip-reset") is True

    def test_window_expires(self):
        limiter = RateLimiter(max_requests=2, window_seconds=1)
        limiter.is_allowed("ip-exp")
        limiter.is_allowed("ip-exp")
        assert limiter.is_allowed("ip-exp") is False
        time.sleep(1.1)
        assert limiter.is_allowed("ip-exp") is True
