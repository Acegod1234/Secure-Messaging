import logging
import ssl
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routes import auth, users
from .database import create_tables
from .config import config

# Configure file-based logging (satisfies file persistence requirement)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Secure Messaging — Auth Service",
    description="Handles user registration, login, JWT issuance, and public key distribution.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)


@app.on_event("startup")
def startup():
    logger.info("Auth Service starting up...")
    create_tables()
    logger.info("Database tables created/verified.")


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "auth-service"}
