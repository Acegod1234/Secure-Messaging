"""Unit tests for NonceManager."""
import pytest
import time
import threading
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from relay_server.nonce_manager import NonceManager


class TestNonceManager:
    def setup_method(self):
        self.manager = NonceManager(expiry_seconds=5)

    def test_new_nonce_accepted(self):
        assert self.manager.check_and_store("nonce-abc-123") is True

    def test_duplicate_nonce_rejected(self):
        self.manager.check_and_store("nonce-dup")
        assert self.manager.check_and_store("nonce-dup") is False

    def test_different_nonces_accepted(self):
        assert self.manager.check_and_store("nonce-1") is True
        assert self.manager.check_and_store("nonce-2") is True

    def test_size_increases_with_new_nonces(self):
        initial = self.manager.size()
        self.manager.check_and_store("nonce-size-test")
        assert self.manager.size() == initial + 1

    def test_expired_nonces_cleaned_up(self):
        manager = NonceManager(expiry_seconds=1)
        manager.check_and_store("nonce-exp")
        time.sleep(2)
        manager._remove_expired()
        assert manager.size() == 0

    def test_thread_safety(self):
        """Multiple threads storing nonces simultaneously should not corrupt state."""
        results = []
        nonce = "shared-nonce"

        def try_store():
            results.append(self.manager.check_and_store(nonce))

        threads = [threading.Thread(target=try_store) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Only one thread should succeed
        assert results.count(True) == 1
        assert results.count(False) == 9
