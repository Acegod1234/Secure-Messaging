"""Unit tests for security.py — encryption, hashing, token generation."""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from auth_service.security import (
    hash_password, verify_password,
    generate_token, decode_token,
    generate_nonce, validate_request_timestamp
)


class TestPasswordHashing:
    def test_hash_returns_string(self):
        result = hash_password("mypassword123")
        assert isinstance(result, str)

    def test_hash_is_not_plaintext(self):
        result = hash_password("mypassword123")
        assert result != "mypassword123"

    def test_verify_correct_password(self):
        hashed = hash_password("correct_password")
        assert verify_password("correct_password", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_same_password_different_hashes(self):
        """Argon2 uses salting — same password produces different hashes."""
        h1 = hash_password("password")
        h2 = hash_password("password")
        assert h1 != h2


class TestTokenGeneration:
    def test_generate_token_returns_string(self):
        token = generate_token("user-123", "alice", "user")
        assert isinstance(token, str)
        assert len(token) > 0

    def test_decode_valid_token(self):
        token = generate_token("user-123", "alice", "user")
        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "user-123"
        assert payload["username"] == "alice"
        assert payload["role"] == "user"

    def test_token_contains_jti(self):
        """Each token must have a unique ID for replay prevention."""
        token = generate_token("user-123", "alice", "user")
        payload = decode_token(token)
        assert "jti" in payload

    def test_two_tokens_have_different_jti(self):
        t1 = generate_token("user-123", "alice", "user")
        t2 = generate_token("user-123", "alice", "user")
        p1, p2 = decode_token(t1), decode_token(t2)
        assert p1["jti"] != p2["jti"]

    def test_admin_token_shorter_expiry(self):
        """Admins get a 15-min token, users get 30-min."""
        admin_token = generate_token("a1", "admin_user", "admin")
        user_token = generate_token("u1", "normal_user", "user")
        ap = decode_token(admin_token)
        up = decode_token(user_token)
        admin_life = ap["exp"] - ap["iat"]
        user_life = up["exp"] - up["iat"]
        assert admin_life < user_life

    def test_tampered_token_fails(self):
        token = generate_token("user-123", "alice", "user")
        tampered = token[:-5] + "XXXXX"
        payload = decode_token(tampered)
        assert payload is None

    def test_decode_invalid_token(self):
        payload = decode_token("this.is.not.a.token")
        assert payload is None


class TestNonceAndTimestamp:
    def test_generate_nonce_is_string(self):
        nonce = generate_nonce()
        assert isinstance(nonce, str)
        assert len(nonce) > 0

    def test_nonces_are_unique(self):
        nonces = {generate_nonce() for _ in range(100)}
        assert len(nonces) == 100

    def test_valid_timestamp_accepted(self):
        ts = datetime.utcnow().isoformat()
        assert validate_request_timestamp(ts) is True

    def test_expired_timestamp_rejected(self):
        old = (datetime.utcnow() - timedelta(minutes=10)).isoformat()
        assert validate_request_timestamp(old) is False

    def test_future_timestamp_rejected(self):
        future = (datetime.utcnow() + timedelta(minutes=10)).isoformat()
        assert validate_request_timestamp(future) is False

    def test_invalid_timestamp_format(self):
        assert validate_request_timestamp("not-a-date") is False
