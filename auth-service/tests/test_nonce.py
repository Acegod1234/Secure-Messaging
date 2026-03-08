"""Unit tests for timestamp and nonce validation."""
import pytest
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from auth_service.security import validate_request_timestamp, generate_nonce


class TestTimestampValidation:
    def test_now_is_valid(self):
        assert validate_request_timestamp(datetime.utcnow().isoformat()) is True

    def test_4_minutes_ago_is_valid(self):
        ts = (datetime.utcnow() - timedelta(minutes=4)).isoformat()
        assert validate_request_timestamp(ts) is True

    def test_6_minutes_ago_is_invalid(self):
        ts = (datetime.utcnow() - timedelta(minutes=6)).isoformat()
        assert validate_request_timestamp(ts) is False

    def test_future_timestamp_invalid(self):
        ts = (datetime.utcnow() + timedelta(minutes=2)).isoformat()
        assert validate_request_timestamp(ts) is False

    def test_empty_string_invalid(self):
        assert validate_request_timestamp("") is False

    def test_none_type_invalid(self):
        assert validate_request_timestamp(None) is False  # type: ignore

    def test_garbage_string_invalid(self):
        assert validate_request_timestamp("hello world") is False


class TestNonceGeneration:
    def test_uniqueness_over_1000_iterations(self):
        nonces = [generate_nonce() for _ in range(1000)]
        assert len(set(nonces)) == 1000

    def test_nonce_is_non_empty(self):
        assert len(generate_nonce()) > 0
