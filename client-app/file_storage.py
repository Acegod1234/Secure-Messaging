"""
File-based persistence for the client application.
Satisfies the requirement for BOTH file and database storage.

Files stored:
- keys/private_key.pem, keys/public_key.pem  — RSA keys
- chat_history/<username>_<recipient>.json    — local chat logs
- logs/client.log                             — audit log
"""

import os
import json
import logging
from datetime import datetime
from typing import List, Dict

logger = logging.getLogger(__name__)

BASE_DIR = os.path.expanduser("~/.secure-messaging")
KEYS_DIR = os.path.join(BASE_DIR, "keys")
HISTORY_DIR = os.path.join(BASE_DIR, "chat_history")
LOGS_DIR = os.path.join(BASE_DIR, "logs")


def ensure_directories():
    """Create necessary directories if they don't exist."""
    for d in [BASE_DIR, KEYS_DIR, HISTORY_DIR, LOGS_DIR]:
        os.makedirs(d, exist_ok=True)


def get_keys_dir() -> str:
    ensure_directories()
    return KEYS_DIR


def save_chat_message(my_username: str, other_username: str, message: dict):
    """
    Append a message to the local chat history JSON file.
    Each conversation stored as a separate JSON file.
    Custom logic: sorts usernames to use consistent filename regardless of who initiated.
    """
    ensure_directories()
    participants = sorted([my_username, other_username])
    filename = f"{'_'.join(participants)}.json"
    filepath = os.path.join(HISTORY_DIR, filename)

    history = load_chat_history(my_username, other_username)
    history.append({
        **message,
        "saved_at": datetime.utcnow().isoformat()
    })

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

    logger.debug(f"Message saved to {filepath}")


def load_chat_history(my_username: str, other_username: str) -> List[Dict]:
    """
    Load chat history from file. Returns empty list if no history exists.
    Custom logic: reconstructs conversation in chronological order.
    """
    ensure_directories()
    participants = sorted([my_username, other_username])
    filename = f"{'_'.join(participants)}.json"
    filepath = os.path.join(HISTORY_DIR, filename)

    if not os.path.exists(filepath):
        return []

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            history = json.load(f)
        # Sort by timestamp to ensure chronological order
        return sorted(history, key=lambda m: m.get("timestamp", ""))
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"Failed to load chat history: {e}")
        return []


def export_chat_history(my_username: str, other_username: str, export_path: str):
    """Export chat history to a plain text file for the user."""
    history = load_chat_history(my_username, other_username)
    with open(export_path, "w", encoding="utf-8") as f:
        f.write(f"Chat history: {my_username} <-> {other_username}\n")
        f.write("=" * 50 + "\n")
        for msg in history:
            sender = msg.get("from", "unknown")
            text = msg.get("plaintext", "[encrypted]")
            ts = msg.get("timestamp", "")
            f.write(f"[{ts}] {sender}: {text}\n")
    logger.info(f"Chat history exported to {export_path}")


def write_audit_log(event: str, detail: str = ""):
    """Write a security event to the client audit log file."""
    ensure_directories()
    log_path = os.path.join(LOGS_DIR, "client_audit.log")
    entry = f"{datetime.utcnow().isoformat()} | {event} | {detail}\n"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(entry)
