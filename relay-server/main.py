import json
import logging
import httpx
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from .config import config
from .nonce_manager import NonceManager
from .rate_limiter import RateLimiter
from .websocket_handler import ConnectionManager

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
    title="Secure Messaging — Relay Server",
    description="Routes encrypted messages between clients. Never decrypts content.",
    version="1.0.0"
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

nonce_manager = NonceManager(expiry_seconds=config.NONCE_EXPIRY_SECONDS)
rate_limiter = RateLimiter(max_requests=config.RATE_LIMIT_REQUESTS,
                           window_seconds=config.RATE_LIMIT_WINDOW_SECONDS)
connection_manager = ConnectionManager()


async def verify_token(authorization: Optional[str] = Header(None)) -> dict:
    """Validate JWT by calling the auth service. Returns token payload."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    async with httpx.AsyncClient(verify=config.TLS_CERT_FILE) as client:
        resp = await client.post(
            f"{config.AUTH_SERVICE_URL}/auth/validate-token",
            headers={"Authorization": authorization}
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return resp.json()


class SendMessageRequest(BaseModel):
    recipient: str
    encrypted_blob: str  # AES-encrypted message, base64-encoded
    nonce: str           # Unique request nonce for replay prevention
    timestamp: str       # ISO timestamp for temporal validation


@app.post("/messages/send")
async def send_message(request: Request, body: SendMessageRequest,
                       token_data: dict = Depends(verify_token)):
    """
    Send an encrypted message to a recipient.
    Security checks: rate limit → timestamp → nonce → relay
    """
    client_ip = request.client.host

    # 1. Rate limiting — block DoS by IP
    if not rate_limiter.is_allowed(client_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again later.")

    # 2. Timestamp validation — reject stale requests
    try:
        req_time = datetime.fromisoformat(body.timestamp)
        age = (datetime.utcnow() - req_time).total_seconds()
        if age < 0 or age > config.NONCE_EXPIRY_SECONDS:
            raise HTTPException(status_code=400, detail="Request timestamp out of acceptable window")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp format")

    # 3. Nonce check — prevent replay attacks
    if not nonce_manager.check_and_store(body.nonce):
        raise HTTPException(status_code=400, detail="Duplicate nonce detected — replay attack prevented")

    sender = token_data["username"]

    # 4. Relay the encrypted blob (server never sees plaintext)
    delivered = await connection_manager.relay_message(
        sender=sender,
        recipient=body.recipient,
        encrypted_blob=body.encrypted_blob,
        nonce=body.nonce,
    )

    return {"status": "delivered" if delivered else "queued", "recipient": body.recipient}


@app.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    """WebSocket endpoint for real-time message reception."""
    from jose import jwt as jose_jwt, JWTError
    try:
        payload = jose_jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        username = payload["username"]
    except JWTError:
        await websocket.close(code=1008)
        return

    await connection_manager.connect(username, websocket)
    await connection_manager.broadcast_status(username, "online")
    try:
        while True:
            await websocket.receive_text()  # Keep connection alive
    except WebSocketDisconnect:
        connection_manager.disconnect(username)
        await connection_manager.broadcast_status(username, "offline")


@app.get("/online-users")
async def get_online_users(token_data: dict = Depends(verify_token)):
    return {"online_users": connection_manager.get_online_users()}


@app.get("/health")
def health():
    return {"status": "ok", "service": "relay-server"}
