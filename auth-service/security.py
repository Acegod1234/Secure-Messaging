import uuid
import logging
from datetime import datetime, timedelta
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt
from .config import config

logger = logging.getLogger(__name__)

# Argon2 chosen over bcrypt for memory-hardness against GPU brute-force attacks
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using Argon2. Never store plaintext passwords."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against its hash.
    Uses constant-time comparison internally to prevent timing attacks.
    """
    return pwd_context.verify(plain_password, hashed_password)


def generate_token(user_id: str, username: str, role: str) -> str:
    """
    Generate a signed JWT with custom expiry logic based on user role.
    Admins receive shorter-lived tokens (stricter security).
    Each token includes a unique JTI (JWT ID) to support replay prevention.
    """
    if role == "admin":
        expiry_minutes = config.ADMIN_TOKEN_EXPIRE_MINUTES  # 15 mins
    else:
        expiry_minutes = config.ACCESS_TOKEN_EXPIRE_MINUTES  # 30 mins

    now = datetime.utcnow()
    payload = {
        "sub": user_id,
        "username": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=expiry_minutes),
        "jti": str(uuid.uuid4()),  # Unique token ID — used for replay detection
    }
    token = jwt.encode(payload, config.SECRET_KEY, algorithm=config.ALGORITHM)
    logger.info(f"Token issued for user {username} with role {role}")
    return token


def decode_token(token: str) -> Optional[dict]:
    """
    Decode and validate a JWT token.
    Returns the payload dict if valid, None if expired or tampered.
    """
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning(f"Token validation failed: {e}")
        return None


def generate_nonce() -> str:
    """Generate a cryptographically secure random nonce (UUID4)."""
    return str(uuid.uuid4())


def validate_request_timestamp(timestamp_str: str, window_seconds: int = 300) -> bool:
    """
    Validate that a request timestamp is within the acceptable window.
    Rejects requests older than window_seconds to prevent replay attacks.
    Time complexity: O(1)
    """
    try:
        request_time = datetime.fromisoformat(timestamp_str)
        now = datetime.utcnow()
        age_seconds = (now - request_time).total_seconds()
        if age_seconds < 0 or age_seconds > window_seconds:
            logger.warning(f"Request timestamp out of window: age={age_seconds}s")
            return False
        return True
    except (ValueError, TypeError) as e:
        logger.warning(f"Invalid timestamp format: {e}")
        return False
