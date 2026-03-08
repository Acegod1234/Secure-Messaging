# 🔒 SecureChat — End-to-End Encrypted Messaging System

A distributed, secure messaging application built in Python. Messages are encrypted client-side using hybrid RSA/AES encryption — the relay server **never sees plaintext**.

## Architecture

```
┌─────────────┐    HTTPS/TLS 1.3    ┌─────────────────┐
│  Client App │ ◄──────────────────► │  Auth Service   │
│  (Tkinter)  │                      │  :8001          │
│             │    WSS + JWT        ┌─────────────────┐
│             │ ◄──────────────────► │  Relay Server   │
└─────────────┘                      │  :8002          │
                                     └────────┬────────┘
                                              │
                                     ┌────────▼────────┐
                                     │   PostgreSQL     │
                                     │   Database       │
                                     └─────────────────┘
```

## Security Features

| Feature | Implementation |
|---|---|
| Data in Transit | TLS 1.3 (HTTPS + WSS) |
| Data at Rest | AES-256-GCM encrypted blobs in PostgreSQL |
| Authentication | JWT (HS256) + Argon2 password hashing |
| MITM Prevention | Certificate pinning (self-signed CA) |
| Replay Prevention | Nonce + timestamp validation on every request |
| DoS Prevention | Sliding window rate limiter (10 req/60s) |
| E2E Encryption | RSA-2048 + AES-256-GCM hybrid encryption |

## Quick Start

### 1. Generate TLS Certificates
```bash
./generate_certs.sh
```

### 2. Start Services with Docker
```bash
docker-compose up --build
```

### 3. Run Client
```bash
cd client-app
pip install -r requirements.txt
python -m client_app.main
```

### 4. Run Tests
```bash
# Auth service tests
cd auth-service && pytest tests/ -v --cov=. --cov-report=html

# Relay server tests
cd relay-server && pytest tests/ -v --cov=. --cov-report=html
```

## Project Structure

```
secure-messaging/
├── auth-service/          # JWT issuance, user registration/login
│   ├── routes/            # API endpoints
│   ├── tests/             # Unit + integration tests
│   └── main.py
├── relay-server/          # Message routing (never decrypts)
│   ├── tests/
│   └── main.py
├── client-app/            # Tkinter GUI client
│   ├── gui/               # Login, Register, Chat forms
│   ├── crypto.py          # RSA + AES encryption
│   ├── network.py         # HTTPS + WebSocket client
│   └── file_storage.py    # Local chat history + key files
├── certs/                 # TLS certificates (CA + server)
├── logs/                  # Service audit logs
└── docker-compose.yml
```

## Git Workflow

```bash
git checkout -b feature/authentication
# ... implement ...
git add . && git commit -m "feat: add JWT auth with Argon2 hashing"
git checkout main && git merge feature/authentication
```

## File Persistence

- **RSA keys**: `~/.secure-messaging/keys/*.pem`
- **Chat history**: `~/.secure-messaging/chat_history/*.json`
- **Audit log**: `~/.secure-messaging/logs/client_audit.log`
- **Database**: PostgreSQL (users, encrypted message blobs, used nonces)
