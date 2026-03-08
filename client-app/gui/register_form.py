import tkinter as tk
import re


class RegisterForm(tk.Frame):
    """
    Registration form with client-side validation.
    Generates RSA keypair on registration and uploads public key.
    """

    BG = "#1e1e2e"
    FG = "#cdd6f4"
    ACCENT = "#89b4fa"
    ERROR = "#f38ba8"
    SUCCESS = "#a6e3a1"
    ENTRY_BG = "#313244"
    BTN_BG = "#89b4fa"
    BTN_FG = "#1e1e2e"
    FONT = ("Segoe UI", 11)
    TITLE_FONT = ("Segoe UI", 18, "bold")

    def __init__(self, master, on_register, on_go_login):
        super().__init__(master, bg=self.BG)
        self._on_register = on_register
        self._on_go_login = on_go_login
        self._build_ui()

    def _build_ui(self):
        self.pack(fill=tk.BOTH, expand=True)

        container = tk.Frame(self, bg=self.BG)
        container.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(container, text="🔒 SecureChat", font=self.TITLE_FONT,
                 bg=self.BG, fg=self.ACCENT).grid(row=0, column=0, columnspan=2, pady=(0, 4))
        tk.Label(container, text="Create a new account", font=("Segoe UI", 10),
                 bg=self.BG, fg=self.FG).grid(row=1, column=0, columnspan=2, pady=(0, 16))

        fields = [
            ("Username", "username", False),
            ("Email", "email", False),
            ("Password", "password", True),
            ("Confirm Password", "confirm", True),
        ]
        self._vars = {}
        self._entries = {}

        for i, (label, key, secret) in enumerate(fields):
            row = 2 + i * 2
            tk.Label(container, text=label, font=self.FONT, bg=self.BG, fg=self.FG,
                     anchor="w").grid(row=row, column=0, columnspan=2, sticky="w")
            var = tk.StringVar()
            entry = tk.Entry(container, textvariable=var, font=self.FONT,
                             bg=self.ENTRY_BG, fg=self.FG, insertbackground=self.FG,
                             relief="flat", width=28, show="•" if secret else "")
            entry.grid(row=row + 1, column=0, columnspan=2, ipady=6, pady=(2, 10), sticky="ew")
            self._vars[key] = var
            self._entries[key] = entry

        self._error_var = tk.StringVar()
        tk.Label(container, textvariable=self._error_var, font=("Segoe UI", 9),
                 bg=self.BG, fg=self.ERROR, wraplength=280).grid(
            row=10, column=0, columnspan=2, pady=(0, 6))

        self._btn = tk.Button(container, text="Create Account", font=("Segoe UI", 11, "bold"),
                               bg=self.BTN_BG, fg=self.BTN_FG, relief="flat",
                               cursor="hand2", command=self._submit, width=26)
        self._btn.grid(row=11, column=0, columnspan=2, ipady=6, pady=(0, 10), sticky="ew")

        tk.Button(container, text="Already have an account? Sign in",
                  font=("Segoe UI", 9), bg=self.BG, fg=self.ACCENT,
                  relief="flat", cursor="hand2",
                  command=self._on_go_login).grid(row=12, column=0, columnspan=2)

        self._entries["username"].focus()

    def _validate(self) -> bool:
        """
        Custom validation logic — own logic rather than built-in validators.
        Checks: non-empty fields, email format, password strength, password match.
        Returns True if all valid.
        """
        username = self._vars["username"].get().strip()
        email = self._vars["email"].get().strip()
        password = self._vars["password"].get()
        confirm = self._vars["confirm"].get()

        if not username or len(username) < 3:
            self._error_var.set("Username must be at least 3 characters")
            return False

        if not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
            self._error_var.set("Please enter a valid email address")
            return False

        if len(password) < 8:
            self._error_var.set("Password must be at least 8 characters")
            return False

        if not any(c.isdigit() for c in password) or not any(c.isalpha() for c in password):
            self._error_var.set("Password must contain both letters and numbers")
            return False

        if password != confirm:
            self._error_var.set("Passwords do not match")
            return False

        self._error_var.set("")
        return True

    def _submit(self):
        if not self._validate():
            return
        self._btn.config(state="disabled", text="Creating account...")
        self.update()
        try:
            self._on_register(
                self._vars["username"].get().strip(),
                self._vars["email"].get().strip(),
                self._vars["password"].get(),
            )
        except Exception as e:
            self._error_var.set(str(e))
        finally:
            self._btn.config(state="normal", text="Create Account")
