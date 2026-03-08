from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.sql import func
from .database import Base
import uuid

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="user")  # "user" or "admin"
    public_key = Column(Text, nullable=True)   # RSA public key stored as PEM string
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

class UsedNonce(Base):
    __tablename__ = "used_nonces"

    nonce = Column(String(64), primary_key=True)
    used_at = Column(DateTime(timezone=True), server_default=func.now())
