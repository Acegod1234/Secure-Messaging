from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import Optional
from ..database import get_db
from ..models import User
from ..security import decode_token

router = APIRouter(prefix="/users", tags=["Users"])


def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    """Dependency: extract and validate JWT, return current user object."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ")[1]
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter(User.id == payload["sub"]).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/me")
def get_my_profile(current_user: User = Depends(get_current_user)):
    """Return the current authenticated user's profile."""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role,
        "public_key": current_user.public_key,
        "created_at": current_user.created_at,
    }


@router.get("/{username}/public-key")
def get_user_public_key(username: str, db: Session = Depends(get_db),
                        current_user: User = Depends(get_current_user)):
    """
    Fetch another user's RSA public key for E2E encryption.
    Only authenticated users can retrieve public keys.
    """
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"username": user.username, "public_key": user.public_key}


@router.get("/")
def list_users(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """List all active users. Used by client to populate recipient list."""
    users = db.query(User).filter(User.is_active == True, User.id != current_user.id).all()
    return [{"username": u.username, "id": u.id} for u in users]
