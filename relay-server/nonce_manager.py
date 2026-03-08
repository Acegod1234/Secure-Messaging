import time
import threading
import logging
from typing import Dict

logger = logging.getLogger(__name__)


class NonceManager:
    """
    In-memory nonce store with automatic expiry.
    Prevents replay attacks by rejecting duplicate nonces within the time window.
    
    Data structure: dict mapping nonce -> timestamp (float)
    Time complexity:
        - check_and_store: O(1) average (dict lookup)
        - cleanup: O(n) but runs in background thread, not in request path
    """

    def __init__(self, expiry_seconds: int = 300):
        self._store: Dict[str, float] = {}
        self._lock = threading.Lock()
        self._expiry = expiry_seconds
        # Start background cleanup thread
        self._cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self._cleanup_thread.start()
        logger.info(f"NonceManager initialised with {expiry_seconds}s expiry window")

    def check_and_store(self, nonce: str) -> bool:
        """
        Check if a nonce is new, then store it atomically.
        Returns True if nonce is valid (first use), False if already seen (replay).
        Thread-safe via lock.
        """
        with self._lock:
            if nonce in self._store:
                logger.warning(f"Replay attack detected — duplicate nonce: {nonce[:8]}...")
                return False
            self._store[nonce] = time.time()
            return True

    def _cleanup_loop(self):
        """Background thread that removes expired nonces every 60 seconds."""
        while True:
            time.sleep(60)
            self._remove_expired()

    def _remove_expired(self):
        """Remove nonces older than the expiry window."""
        now = time.time()
        with self._lock:
            expired = [n for n, t in self._store.items() if now - t > self._expiry]
            for n in expired:
                del self._store[n]
            if expired:
                logger.info(f"Cleaned up {len(expired)} expired nonces")

    def size(self) -> int:
        """Return current number of stored nonces. Used in testing."""
        with self._lock:
            return len(self._store)
