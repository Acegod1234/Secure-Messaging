"""Integration-style tests for relay server logic."""
import pytest
import asyncio
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from relay_server.websocket_handler import ConnectionManager
from relay_server.nonce_manager import NonceManager


class TestConnectionManager:
    def test_is_online_false_initially(self):
        mgr = ConnectionManager()
        assert mgr.is_online("alice") is False

    def test_get_online_users_empty(self):
        mgr = ConnectionManager()
        assert mgr.get_online_users() == []

    def test_disconnect_non_existent_user(self):
        """Should not raise even if user was never connected."""
        mgr = ConnectionManager()
        mgr.disconnect("ghost")  # Should not raise


class TestReplayPrevention:
    def test_replay_attack_scenario(self):
        """
        Simulate a replay attack: attacker captures and resends a valid nonce.
        First request passes, second (replayed) request is rejected.
        """
        manager = NonceManager(expiry_seconds=300)
        captured_nonce = "captured-nonce-from-attacker"

        # Legitimate request
        assert manager.check_and_store(captured_nonce) is True

        # Attacker replays the same nonce
        assert manager.check_and_store(captured_nonce) is False

    def test_unique_nonces_all_pass(self):
        manager = NonceManager(expiry_seconds=300)
        import uuid
        nonces = [str(uuid.uuid4()) for _ in range(50)]
        results = [manager.check_and_store(n) for n in nonces]
        assert all(results)
