from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from ..database import get_db
from ..models import User, UsedNonce
from ..security import (
    hash_password, verify_password, generate_token,
    decode_token, validate_request_timestamp
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    public_key: str  # RSA public key from client


class LoginRequest(BaseModel):
    username: str
    password: str
    nonce: str
    timestamp: str  # ISO format — used for replay prevention


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user. Public key is stored for E2E encryption."""
    if db.query(User).filter(User.username == request.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")
    if db.query(User).filter(User.email == request.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        username=request.username,
        email=request.email,
        hashed_password=hash_password(request.password),
        public_key=request.public_key,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "User registered successfully", "user_id": user.id}


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Login endpoint with replay attack prevention.
    Validates: credentials, timestamp window, and nonce uniqueness.
    """
    # 1. Validate timestamp to prevent replay attacks
    if not validate_request_timestamp(request.timestamp):
        raise HTTPException(status_code=400, detail="Request timestamp expired or invalid")

    # 2. Check nonce has not been used before (O(1) indexed lookup)
    if db.query(UsedNonce).filter(UsedNonce.nonce == request.nonce).first():
        raise HTTPException(status_code=400, detail="Duplicate nonce — possible replay attack")

    # 3. Validate credentials
    user = db.query(User).filter(User.username == request.username).first()
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    # 4. Record nonce as used
    db.add(UsedNonce(nonce=request.nonce))
    user.last_login = datetime.utcnow()
    db.commit()

    # 5. Issue JWT
    token = generate_token(user.id, user.username, user.role)
    return TokenResponse(access_token=token, username=user.username, role=user.role)


@router.post("/validate-token")
def validate_token(authorization: Optional[str] = Header(None)):
    """Validate a JWT token. Used by relay server to verify clients."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.split(" ")[1]
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"valid": True, "user_id": payload["sub"], "username": payload["username"], "role": payload["role"]}
