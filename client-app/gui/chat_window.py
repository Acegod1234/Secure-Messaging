import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime


class ChatWindow(tk.Frame):
    """
    Main chat interface.
    Shows user list on left, message thread on right.
    User-controlled: can select recipient, send, export history, logout.
    """

    BG = "#1e1e2e"
    SIDEBAR_BG = "#181825"
    CHAT_BG = "#1e1e2e"
    BUBBLE_SENT = "#89b4fa"
    BUBBLE_RECV = "#313244"
    FG = "#cdd6f4"
    ACCENT = "#89b4fa"
    MUTED = "#6c7086"
    ENTRY_BG = "#313244"
    FONT = ("Segoe UI", 11)
    FONT_BOLD = ("Segoe UI", 11, "bold")
    FONT_SMALL = ("Segoe UI", 9)

    def __init__(self, master, username: str, on_send, on_user_select, on_logout, on_export):
        super().__init__(master, bg=self.BG)
        self._username = username
        self._on_send = on_send
        self._on_user_select = on_user_select
        self._on_logout = on_logout
        self._on_export = on_export
        self._selected_user = None
        self._build_ui()

    def _build_ui(self):
        self.pack(fill=tk.BOTH, expand=True)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_chat_panel()

    def _build_sidebar(self):
        sidebar = tk.Frame(self, bg=self.SIDEBAR_BG, width=200)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # Header
        tk.Label(sidebar, text="🔒 SecureChat", font=("Segoe UI", 12, "bold"),
                 bg=self.SIDEBAR_BG, fg=self.ACCENT, pady=10).pack(fill=tk.X)
        tk.Label(sidebar, text=f"Signed in as:", font=self.FONT_SMALL,
                 bg=self.SIDEBAR_BG, fg=self.MUTED).pack(anchor="w", padx=12)
        tk.Label(sidebar, text=self._username, font=self.FONT_BOLD,
                 bg=self.SIDEBAR_BG, fg=self.FG).pack(anchor="w", padx=12, pady=(0, 8))

        ttk.Separator(sidebar, orient="horizontal").pack(fill=tk.X, padx=8, pady=4)

        tk.Label(sidebar, text="Users", font=("Segoe UI", 10, "bold"),
                 bg=self.SIDEBAR_BG, fg=self.MUTED).pack(anchor="w", padx=12, pady=(4, 2))

        # User list
        self._user_listbox = tk.Listbox(
            sidebar, font=self.FONT, bg=self.SIDEBAR_BG, fg=self.FG,
            selectbackground=self.ACCENT, selectforeground="#1e1e2e",
            relief="flat", borderwidth=0, highlightthickness=0
        )
        self._user_listbox.pack(fill=tk.BOTH, expand=True, padx=4)
        self._user_listbox.bind("<<ListboxSelect>>", self._on_user_click)

        # Bottom buttons
        btn_frame = tk.Frame(sidebar, bg=self.SIDEBAR_BG)
        btn_frame.pack(fill=tk.X, pady=8, padx=8)

        tk.Button(btn_frame, text="Export Chat", font=self.FONT_SMALL,
                  bg=self.ENTRY_BG, fg=self.FG, relief="flat", cursor="hand2",
                  command=self._export_chat).pack(fill=tk.X, pady=2, ipady=4)

        tk.Button(btn_frame, text="Logout", font=self.FONT_SMALL,
                  bg="#f38ba8", fg="#1e1e2e", relief="flat", cursor="hand2",
                  command=self._on_logout).pack(fill=tk.X, pady=2, ipady=4)

    def _build_chat_panel(self):
        panel = tk.Frame(self, bg=self.CHAT_BG)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)

        # Header bar
        self._chat_header = tk.Label(panel, text="Select a user to start chatting",
                                      font=self.FONT_BOLD, bg=self.SIDEBAR_BG,
                                      fg=self.FG, pady=12, padx=16, anchor="w")
        self._chat_header.grid(row=0, column=0, sticky="ew")

        # Message display area (scrollable)
        msg_frame = tk.Frame(panel, bg=self.CHAT_BG)
        msg_frame.grid(row=1, column=0, sticky="nsew")
        msg_frame.columnconfigure(0, weight=1)
        msg_frame.rowconfigure(0, weight=1)

        self._msg_canvas = tk.Canvas(msg_frame, bg=self.CHAT_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(msg_frame, orient="vertical", command=self._msg_canvas.yview)
        self._msg_frame_inner = tk.Frame(self._msg_canvas, bg=self.CHAT_BG)

        self._msg_frame_inner.bind("<Configure>",
            lambda e: self._msg_canvas.configure(scrollregion=self._msg_canvas.bbox("all")))

        self._msg_canvas.create_window((0, 0), window=self._msg_frame_inner, anchor="nw")
        self._msg_canvas.configure(yscrollcommand=scrollbar.set)

        self._msg_canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Input area
        input_frame = tk.Frame(panel, bg=self.SIDEBAR_BG, pady=10)
        input_frame.grid(row=2, column=0, sticky="ew", columnspan=2)
        input_frame.columnconfigure(0, weight=1)

        self._msg_entry = tk.Text(input_frame, font=self.FONT, bg=self.ENTRY_BG,
                                   fg=self.FG, insertbackground=self.FG,
                                   height=2, relief="flat", wrap="word",
                                   padx=10, pady=6)
        self._msg_entry.grid(row=0, column=0, sticky="ew", padx=(12, 6), ipady=2)
        self._msg_entry.bind("<Return>", self._on_enter_key)
        self._msg_entry.bind("<Shift-Return>", lambda e: None)  # Allow newline with Shift+Enter

        self._send_btn = tk.Button(input_frame, text="Send ➤", font=self.FONT_BOLD,
                                    bg=self.ACCENT, fg="#1e1e2e", relief="flat",
                                    cursor="hand2", command=self._send_message,
                                    width=8)
        self._send_btn.grid(row=0, column=1, padx=(0, 12), ipady=8)

    def _on_enter_key(self, event):
        self._send_message()
        return "break"

    def _on_user_click(self, event):
        selection = self._user_listbox.curselection()
        if not selection:
            return
        username = self._user_listbox.get(selection[0]).replace(" 🟢", "").replace(" ⚫", "").strip()
        self._selected_user = username
        self._chat_header.config(text=f"Chat with {username}")
        self._on_user_select(username)

    def _send_message(self):
        if not self._selected_user:
            messagebox.showwarning("No recipient", "Please select a user to chat with.")
            return
        text = self._msg_entry.get("1.0", tk.END).strip()
        if not text:
            return
        self._msg_entry.delete("1.0", tk.END)
        self._on_send(self._selected_user, text)

    def _export_chat(self):
        if not self._selected_user:
            messagebox.showinfo("Export", "Select a conversation first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
            title="Export Chat History"
        )
        if path:
            self._on_export(self._selected_user, path)
            messagebox.showinfo("Exported", f"Chat history saved to:\n{path}")

    def display_message(self, sender: str, text: str, timestamp: str = None):
        """Render a message bubble in the chat area."""
        is_mine = sender == self._username
        ts = timestamp or datetime.utcnow().strftime("%H:%M")

        row_frame = tk.Frame(self._msg_frame_inner, bg=self.CHAT_BG)
        row_frame.pack(fill=tk.X, padx=10, pady=3, anchor="e" if is_mine else "w")

        bubble_color = self.BUBBLE_SENT if is_mine else self.BUBBLE_RECV
        fg_color = "#1e1e2e" if is_mine else self.FG

        bubble = tk.Label(row_frame, text=text, font=self.FONT, bg=bubble_color,
                          fg=fg_color, wraplength=350, justify="left",
                          padx=12, pady=8)
        bubble.pack(anchor="e" if is_mine else "w")

        tk.Label(row_frame, text=f"{sender} · {ts}", font=self.FONT_SMALL,
                 bg=self.CHAT_BG, fg=self.MUTED).pack(anchor="e" if is_mine else "w")

        # Auto-scroll to bottom
        self._msg_canvas.update_idletasks()
        self._msg_canvas.yview_moveto(1.0)

    def update_user_list(self, users: list, online_users: list = None):
        """Refresh the sidebar user list with online/offline indicators."""
        online = set(online_users or [])
        self._user_listbox.delete(0, tk.END)
        for user in users:
            indicator = " 🟢" if user in online else " ⚫"
            self._user_listbox.insert(tk.END, user + indicator)

    def load_history(self, messages: list):
        """Display a list of historical messages in the chat area."""
        for widget in self._msg_frame_inner.winfo_children():
            widget.destroy()
        for msg in messages:
            self.display_message(
                sender=msg.get("from", "unknown"),
                text=msg.get("plaintext", ""),
                timestamp=msg.get("timestamp", "")[:16].replace("T", " ")
            )
