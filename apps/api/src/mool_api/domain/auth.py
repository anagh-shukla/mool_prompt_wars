"""Authentication provider protocol and local Argon2id + signed-cookie implementation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from typing import Literal, Protocol

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

Role = Literal["viewer", "dept_officer", "admin"]

_HASHER = PasswordHasher()


@dataclass(frozen=True)
class AuthenticatedUser:
    """Authenticated principal with role and department scope."""

    user_id: str
    username: str
    role: Role
    department: str | None


class AuthProvider(Protocol):
    """Swappable authentication interface (Local now, OIDC-ready)."""

    def hash_password(self, plain_password: str) -> str:
        """Hash a plaintext password."""
        ...

    def verify_password(self, plain_password: str, password_hash: str) -> bool:
        """Verify plaintext password against stored hash."""
        ...

    def create_session_token(self, user: AuthenticatedUser, ttl_seconds: int = 28800) -> str:
        """Issue a signed session token."""
        ...

    def verify_session_token(self, token: str) -> AuthenticatedUser | None:
        """Validate and decode a signed session token."""
        ...


class LocalArgon2AuthProvider:
    """Local Argon2id password + HMAC-SHA256 signed session token provider."""

    def __init__(self, secret_key: str) -> None:
        if not secret_key:
            secret_key = secrets.token_hex(32)
        self._secret = secret_key.encode("utf-8")

    def hash_password(self, plain_password: str) -> str:
        """Hash password with Argon2id."""
        return _HASHER.hash(plain_password)

    def verify_password(self, plain_password: str, password_hash: str) -> bool:
        """Verify password with Argon2id."""
        try:
            return _HASHER.verify(password_hash, plain_password)
        except VerifyMismatchError:
            return False

    def create_session_token(self, user: AuthenticatedUser, ttl_seconds: int = 28800) -> str:
        """Create signed base64url session token."""
        payload = {
            "uid": user.user_id,
            "sub": user.username,
            "role": user.role,
            "dept": user.department,
            "exp": int(time.time()) + ttl_seconds,
        }
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        b64 = base64.urlsafe_b64encode(raw).decode("ascii")
        sig = hmac.new(self._secret, b64.encode("ascii"), hashlib.sha256).hexdigest()
        return f"{b64}.{sig}"

    def verify_session_token(self, token: str) -> AuthenticatedUser | None:
        """Verify HMAC signature and expiry of session token."""
        if "." not in token:
            return None
        b64, sig = token.rsplit(".", 1)
        expected = hmac.new(self._secret, b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        try:
            payload = json.loads(base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        role = payload.get("role")
        if role not in ("viewer", "dept_officer", "admin"):
            return None
        return AuthenticatedUser(
            user_id=str(payload["uid"]),
            username=str(payload["sub"]),
            role=role,
            department=payload.get("dept"),
        )
