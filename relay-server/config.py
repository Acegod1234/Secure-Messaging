import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/secure_messaging")
    AUTH_SERVICE_URL: str = os.getenv("AUTH_SERVICE_URL", "https://localhost:8001")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "supersecretkey-change-in-production")
    ALGORITHM: str = "HS256"
    NONCE_EXPIRY_SECONDS: int = 300
    RATE_LIMIT_REQUESTS: int = 10
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    TLS_CERT_FILE: str = os.getenv("TLS_CERT_FILE", "../certs/server.crt")
    TLS_KEY_FILE: str = os.getenv("TLS_KEY_FILE", "../certs/server.key")
    LOG_FILE: str = os.getenv("LOG_FILE", "../logs/relay-server.log")

config = Config()
