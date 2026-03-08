"""
SecureChat Client — Main Application Entry Point
Wires together: GUI forms, crypto layer, network layer, file storage.
"""

import tkinter as tk
from tkinter import messagebox
import logging
import os

from .crypto import generate_rsa_keypair, load_private_key, load_public_key, encrypt_message, decrypt_message
from .network import register_user, login_user, get_user_public_key, list_users, send_encrypted_message, WebSocketClient
from .file_storage import get_keys_dir, save_chat_message, load_chat_history, export_chat_history, write_audit_log
from .gui.login_form import LoginForm
from .gui.register_form import RegisterForm
from .gui.chat_window import ChatWindow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

WINDOW_W, WINDOW_H = 900, 620


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SecureChat")
        self.geometry(f"{WINDOW_W}x{WINDOW_H}")
        self.configure(bg="#1e1e2e")
        self.resizable(True, True)
        self.minsize(700, 500)

        self._token = None
        self._username = None
        self._private_key = None
        self._ws_client = None
        self._current_frame = None

        self._show_login()

    # ──────────────── Frame Management ────────────────

    def _clear_frame(self):
        if self._current_frame:
            self._current_frame.destroy()

    def _show_login(self):
        self._clear_frame()
        self._current_frame = LoginForm(self, on_login=self._handle_login,
                                         on_go_register=self._show_register)

    def _show_register(self):
        self._clear_frame()
        self._current_frame = RegisterForm(self, on_register=self._handle_register,
                                            on_go_login=self._show_login)

    def _show_chat(self):
        self._clear_frame()
        self._current_frame = ChatWindow(
            self,
            username=self._username,
            on_send=self._handle_send,
            on_user_select=self._handle_user_select,
            on_logout=self._handle_logout,
            on_export=self._handle_export,
        )
        self._load_user_list()

    # ──────────────── Auth Handlers ────────────────

    def _handle_register(self, username: str, email: str, password: str):
        keys_dir = get_keys_dir()
        public_key, private_key = generate_rsa_keypair(save_dir=keys_dir)
        result = register_user(username, email, password, public_key)
        write_audit_log("REGISTER", f"user={username}")
        messagebox.showinfo("Registered", "Account created! Please sign in.")
        self._show_login()

    def _handle_login(self, username: str, password: str):
        result = login_user(username, password)
        if not result:
            raise Exception("Invalid username or password")

        self._token = result["access_token"]
        self._username = result["username"]

        # Load private key from file
        keys_dir = get_keys_dir()
        try:
            self._private_key = load_private_key(keys_dir)
        except FileNotFoundError:
            raise Exception("No keypair found. Please register first or move your key files.")

        write_audit_log("LOGIN", f"user={username}")

        # Start WebSocket for real-time messages
        self._ws_client = WebSocketClient(
            token=self._token,
            on_message=self._handle_incoming_message,
            on_status=self._handle_status_update,
        )
        self._ws_client.connect()
        self._show_chat()

    def _handle_logout(self):
        if self._ws_client:
            self._ws_client.disconnect()
        write_audit_log("LOGOUT", f"user={self._username}")
        self._token = None
        self._username = None
        self._private_key = None
        self._show_login()

    # ──────────────── Chat Handlers ────────────────

    def _handle_send(self, recipient: str, plaintext: str):
        try:
            recipient_public_key = get_user_public_key(self._token, recipient)
            if not recipient_public_key:
                messagebox.showerror("Error", f"Could not fetch public key for {recipient}")
                return

            encrypted_blob = encrypt_message(plaintext, recipient_public_key)
            send_encrypted_message(self._token, recipient, encrypted_blob)

            # Display in UI and save locally
            from datetime import datetime
            ts = datetime.utcnow().isoformat()
            self._current_frame.display_message(self._username, plaintext, ts[:16].replace("T", " "))
            save_chat_message(self._username, recipient, {
                "from": self._username, "to": recipient,
                "plaintext": plaintext, "timestamp": ts
            })

        except Exception as e:
            messagebox.showerror("Send Failed", str(e))

    def _handle_incoming_message(self, data: dict):
        """Called on WebSocket message receipt. Decrypt and display."""
        try:
            sender = data["from"]
            encrypted_blob = data["encrypted_blob"]
            plaintext = decrypt_message(encrypted_blob, self._private_key)

            from datetime import datetime
            ts = datetime.utcnow().isoformat()
            self.after(0, lambda: self._current_frame.display_message(
                sender, plaintext, ts[:16].replace("T", " ")))

            save_chat_message(self._username, sender, {
                "from": sender, "to": self._username,
                "plaintext": plaintext, "timestamp": ts
            })
            write_audit_log("MESSAGE_RECEIVED", f"from={sender}")

        except Exception as e:
            logger.error(f"Failed to handle incoming message: {e}")

    def _handle_status_update(self, data: dict):
        """Update user list when someone goes online/offline."""
        self.after(0, self._load_user_list)

    def _handle_user_select(self, username: str):
        """Load chat history when user selects a conversation."""
        history = load_chat_history(self._username, username)
        self._current_frame.load_history(history)

    def _handle_export(self, other_user: str, path: str):
        export_chat_history(self._username, other_user, path)

    def _load_user_list(self):
        try:
            users = list_users(self._token)
            usernames = [u["username"] for u in users]
            self._current_frame.update_user_list(usernames)
        except Exception as e:
            logger.error(f"Failed to load user list: {e}")


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
