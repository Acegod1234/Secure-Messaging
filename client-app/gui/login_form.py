import tkinter as tk
from tkinter import ttk, messagebox


class LoginForm(tk.Frame):
    """
    Login form — form-based interface with validation.
    Clear, consistent styling using ttk widgets.
    User-controlled: can switch to register or quit.
    """

    BG = "#1e1e2e"
    FG = "#cdd6f4"
    ACCENT = "#89b4fa"
    ERROR = "#f38ba8"
    ENTRY_BG = "#313244"
    BTN_BG = "#89b4fa"
    BTN_FG = "#1e1e2e"
    FONT = ("Segoe UI", 11)
    TITLE_FONT = ("Segoe UI", 18, "bold")

    def __init__(self, master, on_login, on_go_register):
        super().__init__(master, bg=self.BG)
        self._on_login = on_login
        self._on_go_register = on_go_register
        self._build_ui()

    def _build_ui(self):
        self.pack(fill=tk.BOTH, expand=True)

        # Outer padding frame
        container = tk.Frame(self, bg=self.BG)
        container.place(relx=0.5, rely=0.5, anchor="center")

        # Title
        tk.Label(container, text="🔒 SecureChat", font=self.TITLE_FONT,
                 bg=self.BG, fg=self.ACCENT).grid(row=0, column=0, columnspan=2, pady=(0, 6))
        tk.Label(container, text="Sign in to your account", font=("Segoe UI", 10),
                 bg=self.BG, fg=self.FG).grid(row=1, column=0, columnspan=2, pady=(0, 20))

        # Username field
        tk.Label(container, text="Username", font=self.FONT, bg=self.BG, fg=self.FG,
                 anchor="w").grid(row=2, column=0, columnspan=2, sticky="w")
        self._username_var = tk.StringVar()
        self._username_entry = tk.Entry(container, textvariable=self._username_var,
                                        font=self.FONT, bg=self.ENTRY_BG, fg=self.FG,
                                        insertbackground=self.FG, relief="flat",
                                        width=28)
        self._username_entry.grid(row=3, column=0, columnspan=2, ipady=6, pady=(2, 12), sticky="ew")

        # Password field
        tk.Label(container, text="Password", font=self.FONT, bg=self.BG, fg=self.FG,
                 anchor="w").grid(row=4, column=0, columnspan=2, sticky="w")
        self._password_var = tk.StringVar()
        self._password_entry = tk.Entry(container, textvariable=self._password_var,
                                        show="•", font=self.FONT, bg=self.ENTRY_BG,
                                        fg=self.FG, insertbackground=self.FG,
                                        relief="flat", width=28)
        self._password_entry.grid(row=5, column=0, columnspan=2, ipady=6, pady=(2, 6), sticky="ew")

        # Error label (hidden until needed)
        self._error_var = tk.StringVar()
        self._error_label = tk.Label(container, textvariable=self._error_var,
                                      font=("Segoe UI", 9), bg=self.BG, fg=self.ERROR)
        self._error_label.grid(row=6, column=0, columnspan=2, pady=(0, 8))

        # Login button
        self._login_btn = tk.Button(container, text="Sign In", font=("Segoe UI", 11, "bold"),
                                     bg=self.BTN_BG, fg=self.BTN_FG, relief="flat",
                                     cursor="hand2", activebackground=self.ACCENT,
                                     command=self._submit, width=26)
        self._login_btn.grid(row=7, column=0, columnspan=2, ipady=6, pady=(0, 12), sticky="ew")

        # Register link
        tk.Button(container, text="Don't have an account? Register",
                  font=("Segoe UI", 9), bg=self.BG, fg=self.ACCENT,
                  relief="flat", cursor="hand2",
                  command=self._on_go_register).grid(row=8, column=0, columnspan=2)

        # Bind Enter key
        self._password_entry.bind("<Return>", lambda e: self._submit())
        self._username_entry.focus()

    def _submit(self):
        """Validate form inputs before calling login handler."""
        username = self._username_var.get().strip()
        password = self._password_var.get()

        if not username:
            self._show_error("Username is required")
            return
        if not password:
            self._show_error("Password is required")
            return

        self._show_error("")
        self._login_btn.config(state="disabled", text="Signing in...")
        self.update()

        try:
            self._on_login(username, password)
        except Exception as e:
            self._show_error(str(e))
        finally:
            self._login_btn.config(state="normal", text="Sign In")

    def _show_error(self, msg: str):
        self._error_var.set(msg)
