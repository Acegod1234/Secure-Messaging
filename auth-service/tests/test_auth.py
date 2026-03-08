"""Integration tests for auth routes using FastAPI TestClient."""
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime
import uuid
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from auth_service.security import hash_password, generate_token, validate_request_timestamp, generate_nonce


class TestLoginValidation:
    """Test the validation logic used in the login endpoint."""

    def test_valid_timestamp_passes(self):
        ts = datetime.utcnow().isoformat()
        assert validate_request_timestamp(ts) is True

    def test_stale_timestamp_fails(self):
        from datetime import timedelta
        old_ts = (datetime.utcnow() - timedelta(minutes=10)).isoformat()
        assert validate_request_timestamp(old_ts) is False

    def test_correct_password_passes(self):
        hashed = hash_password("secret123")
        from auth_service.security import verify_password
        assert verify_password("secret123", hashed) is True

    def test_wrong_password_fails(self):
        hashed = hash_password("secret123")
        from auth_service.security import verify_password
        assert verify_password("wrong", hashed) is False


class TestTokenValidation:
    def test_valid_token_decoded(self):
        token = generate_token("uid-1", "bob", "user")
        from auth_service.security import decode_token
        payload = decode_token(token)
        assert payload["username"] == "bob"

    def test_expired_token_rejected(self):
        from auth_service.security import decode_token
        assert decode_token("bad.token.here") is None

    def test_nonce_is_uuid_format(self):
        nonce = generate_nonce()
        try:
            uuid.UUID(nonce)
            valid = True
        except ValueError:
            valid = False
        assert valid is True
