"""Admin demo authentication adapter using HMAC-SHA256 signed bearer tokens."""

import base64
import hashlib
import hmac
import json
import time

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/admin", tags=["admin-auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def issue_admin_token(username: str, secret: str, ttl_seconds: int = 3600) -> str:
    """Create a signed stateless token encoding username and expiration timestamp."""
    payload = {
        "sub": username,
        "exp": int(time.time()) + ttl_seconds,
    }
    encoded_payload = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(
        secret.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{encoded_payload}.{_b64_encode(signature)}"


def verify_admin_token(token: str, secret: str) -> str | None:
    """Validate token signature and expiration; return username or None."""
    parts = token.split(".")
    if len(parts) != 2:
        return None
    encoded_payload, encoded_sig = parts
    expected_sig = _b64_encode(
        hmac.new(
            secret.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256
        ).digest()
    )
    if not hmac.compare_digest(encoded_sig, expected_sig):
        return None
    try:
        payload = json.loads(_b64_decode(encoded_payload).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    exp = payload.get("exp")
    sub = payload.get("sub")
    if not isinstance(exp, int) or exp < int(time.time()) or not isinstance(sub, str):
        return None
    return sub


def require_admin_token(
    request: Request,
    authorization: str | None = Header(default=None),
) -> str:
    """FastAPI dependency enforcing a valid admin Bearer token."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing admin bearer token.",
        )
    token = authorization[7:].strip()
    container = request.app.state.container
    username = verify_admin_token(token, container.admin_token_secret)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired admin token.",
        )
    return username


@router.post("/login", response_model=LoginResponse)
def admin_login(payload: LoginRequest, request: Request) -> LoginResponse:
    """Authenticate demo administrator against environment-configured credentials."""
    container = request.app.state.container
    expected_user = container.settings.admin_demo_user
    expected_password = container.settings.admin_demo_password

    if not expected_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ADMIN_DEMO_PASSWORD is not configured.",
        )

    user_ok = hmac.compare_digest(payload.username.strip(), expected_user)
    pass_ok = hmac.compare_digest(payload.password, expected_password)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    ttl = container.settings.admin_token_ttl_seconds
    token = issue_admin_token(expected_user, container.admin_token_secret, ttl_seconds=ttl)
    return LoginResponse(access_token=token, expires_in=ttl, username=expected_user)


@router.get("/me")
def admin_me(username: str = Depends(require_admin_token)) -> dict[str, str]:
    """Return the authenticated admin username."""
    return {"username": username}
