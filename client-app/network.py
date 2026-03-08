"""
Network layer for the client application.
Handles HTTPS communication with Auth and Relay services.
TLS certificate pinning is implemented here to prevent MITM attacks.
"""

import uuid
import ssl
import json
import logging
import threading
import websocket
import httpx
from datetime import datetime, timezone
from typing import Optional, Callable

logger = logging.getLogger(__name__)

AUTH_SERVICE_URL = "https://localhost:8001"
RELAY_SERVICE_URL = "https://localhost:8002"
RELAY_WS_URL = "wss://localhost:8002"
CA_CERT_PATH = "../certs/ca.crt"  # Self-signed CA — certificate pinning


def _get_tls_client() -> httpx.Client:
    """
    Return an HTTPS client that only trusts our self-signed CA.
    This implements certificate pinning — if the certificate changes
    (e.g., a MITM proxy intercepts), the connection is rejected.
    """
    return httpx.Client(verify=CA_CERT_PATH, timeout=10.0)


def register_user(username: str, email: str, password: str, public_key_pem: str) -> dict:
    """Register a new user with the auth service."""
    with _get_tls_client() as client:
        resp = client.post(f"{AUTH_SERVICE_URL}/auth/register", json={
            "username": username,
            "email": email,
            "password": password,
            "public_key": public_key_pem,
        })
    resp.raise_for_status()
    return resp.json()


def login_user(username: str, password: str) -> Optional[dict]:
    """
    Login and receive a JWT token.
    Includes timestamp + nonce in payload for replay attack prevention.
    """
    nonce = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()

    with _get_tls_client() as client:
        resp = client.post(f"{AUTH_SERVICE_URL}/auth/login", json={
            "username": username,
            "password": password,
            "nonce": nonce,
            "timestamp": timestamp,
        })

    if resp.status_code == 200:
        return resp.json()
    logger.warning(f"Login failed: {resp.status_code} {resp.text}")
    return None


def get_user_public_key(token: str, username: str) -> Optional[str]:
    """Fetch another user's RSA public key for encryption."""
    with _get_tls_client() as client:
        resp = client.get(
            f"{AUTH_SERVICE_URL}/users/{username}/public-key",
            headers={"Authorization": f"Bearer {token}"}
        )
    if resp.status_code == 200:
        return resp.json()["public_key"]
    return None


def list_users(token: str) -> list:
    """Get list of registered users."""
    with _get_tls_client() as client:
        resp = client.get(
            f"{AUTH_SERVICE_URL}/users/",
            headers={"Authorization": f"Bearer {token}"}
        )
    if resp.status_code == 200:
        return resp.json()
    return []


def send_encrypted_message(token: str, recipient: str, encrypted_blob: str) -> dict:
    """
    Send an encrypted message via the relay server.
    Includes nonce + timestamp in every request (replay attack prevention).
    """
    nonce = str(uuid.uuid4())
    timestamp = datetime.utcnow().isoformat()

    with _get_tls_client() as client:
        resp = client.post(
            f"{RELAY_SERVICE_URL}/messages/send",
            json={
                "recipient": recipient,
                "encrypted_blob": encrypted_blob,
                "nonce": nonce,
                "timestamp": timestamp,
            },
            headers={"Authorization": f"Bearer {token}"}
        )
    resp.raise_for_status()
    return resp.json()


class WebSocketClient:
    """
    WebSocket client for receiving real-time messages.
    Connects to relay server with JWT token in URL for authentication.
    """

    def __init__(self, token: str, on_message: Callable, on_status: Callable):
        self._token = token
        self._on_message = on_message
        self._on_status = on_status
        self._ws = None
        self._thread = None

    def connect(self):
        """Connect to relay server WebSocket in a background thread."""
        ws_url = f"{RELAY_WS_URL}/ws/{self._token}"

        # Certificate pinning for WebSocket (prevent MITM)
        ssl_ctx = ssl.create_default_context(cafile=CA_CERT_PATH)

        self._ws = websocket.WebSocketApp(
            ws_url,
            on_message=self._handle_message,
            on_error=self._handle_error,
            on_close=self._handle_close,
        )

        self._thread = threading.Thread(
            target=lambda: self._ws.run_forever(sslopt={"context": ssl_ctx}),
            daemon=True
        )
        self._thread.start()
        logger.info("WebSocket client started")

    def _handle_message(self, ws, raw):
        try:
            data = json.loads(raw)
            if data.get("type") == "message":
                self._on_message(data)
            elif data.get("type") == "status":
                self._on_status(data)
        except json.JSONDecodeError:
            logger.error("Failed to parse WebSocket message")

    def _handle_error(self, ws, error):
        logger.error(f"WebSocket error: {error}")

    def _handle_close(self, ws, code, msg):
        logger.info(f"WebSocket closed: {code}")

    def disconnect(self):
        if self._ws:
            self._ws.close()
