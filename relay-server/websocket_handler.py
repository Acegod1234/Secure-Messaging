import json
import logging
from datetime import datetime
from typing import Dict
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages active WebSocket connections.
    Maps username -> WebSocket for message routing.
    The relay server NEVER decrypts message content — it only routes blobs.
    """

    def __init__(self):
        self._connections: Dict[str, WebSocket] = {}

    async def connect(self, username: str, websocket: WebSocket):
        await websocket.accept()
        self._connections[username] = websocket
        logger.info(f"User '{username}' connected via WebSocket")

    def disconnect(self, username: str):
        if username in self._connections:
            del self._connections[username]
            logger.info(f"User '{username}' disconnected")

    async def relay_message(self, sender: str, recipient: str, encrypted_blob: str, nonce: str):
        """
        Relay an encrypted message blob to the recipient.
        The server never sees plaintext — it only forwards the encrypted blob.
        """
        if recipient not in self._connections:
            logger.info(f"Recipient '{recipient}' not online — message will be stored for later delivery")
            return False

        payload = {
            "type": "message",
            "from": sender,
            "encrypted_blob": encrypted_blob,
            "nonce": nonce,
            "timestamp": datetime.utcnow().isoformat(),
        }
        ws = self._connections[recipient]
        await ws.send_text(json.dumps(payload))
        logger.info(f"Message relayed from '{sender}' to '{recipient}'")
        return True

    async def broadcast_status(self, username: str, status: str):
        """Notify all connected users of a user's online/offline status."""
        payload = json.dumps({"type": "status", "username": username, "status": status})
        for user, ws in self._connections.items():
            if user != username:
                try:
                    await ws.send_text(payload)
                except Exception:
                    pass

    def get_online_users(self):
        return list(self._connections.keys())

    def is_online(self, username: str) -> bool:
        return username in self._connections
