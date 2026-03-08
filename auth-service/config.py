import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/secure_messaging")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "supersecretkey-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ADMIN_TOKEN_EXPIRE_MINUTES: int = 15
    NONCE_EXPIRY_SECONDS: int = 300
    MAX_LOGIN_ATTEMPTS: int = 5
    TLS_CERT_FILE: str = os.getenv("TLS_CERT_FILE", "../certs/server.crt")
    TLS_KEY_FILE: str = os.getenv("TLS_KEY_FILE", "../certs/server.key")
    LOG_FILE: str = os.getenv("LOG_FILE", "../logs/auth-service.log")

config = Config()
