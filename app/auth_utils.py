"""JWT authentication, password hashing, and FastAPI RBAC dependencies."""

from __future__ import annotations

import secrets
import threading
import time
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_EXPIRE_MINUTES,
    JWT_ISSUER,
    JWT_SECRET,
)
from database.models import User
from database.session import get_db

_bearer = HTTPBearer(auto_error=False)
_revocation_lock = threading.Lock()
_REVOKED_TOKENS: dict[str, float] = {}
_USER_SESSION_GEN: dict[str, int] = defaultdict(int)

ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "Administrator": (
        "analytics:read",
        "complaints:read",
        "complaints:upload",
        "issue_cases:analyse",
        "root_cause:verify",
        "alerts:acknowledge",
        "interventions:write",
        "reports:generate",
        "audit:read_actors",
        "users:manage",
        "departments:manage",
        "roles:read",
        "system:monitor",
        "preferences:write",
    ),
    "Department Official": (
        "analytics:read",
        "complaints:read",
        "issue_cases:analyse",
        "issue_cases:update_status",
        "root_cause:verify",
        "alerts:acknowledge",
        "interventions:write",
        "reports:generate",
        "preferences:write",
    ),
    "Analyst": (
        "analytics:read",
        "complaints:read",
        "complaints:upload",
        "datasets:read",
        "reports:generate",
        "preferences:write",
    ),
}


def get_permissions_for_role(role_name: str | None) -> list[str]:
    """Return sorted granted permissions for a given role name."""
    if not role_name:
        return []
    return list(ROLE_PERMISSIONS.get(role_name, ()))


def _prune_revoked_tokens_locked(now_ts: float) -> None:
    """Prune expired JWT revocations while holding `_revocation_lock`."""
    expired = [jti for jti, exp_ts in _REVOKED_TOKENS.items() if exp_ts <= now_ts]
    for jti in expired:
        del _REVOKED_TOKENS[jti]


def _is_jti_revoked(jti: str) -> bool:
    """Check whether a JWT ID has been revoked (on logout, refresh, or password reset)."""
    if not jti:
        return False
    now_ts = time.time()
    with _revocation_lock:
        _prune_revoked_tokens_locked(now_ts)
        return jti in _REVOKED_TOKENS


def revoke_access_token(token: str) -> bool:
    """Revoke a signed access JWT by its `jti` until its natural expiry."""
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
        )
    except jwt.PyJWTError:
        return False
    if payload.get("typ", "access") != "access":
        return False
    jti = str(payload.get("jti", ""))
    if not jti:
        return False
    now_ts = time.time()
    exp_ts = float(payload.get("exp", now_ts + JWT_EXPIRE_MINUTES * 60))
    with _revocation_lock:
        _prune_revoked_tokens_locked(now_ts)
        _REVOKED_TOKENS[jti] = exp_ts
    return True


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify plaintext password against stored bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def validate_password_max_bytes(password: str) -> str:
    """Enforce bcrypt's 72-byte UTF-8 ceiling cleanly as a validation error."""
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes.")
    return password


def validate_password_strength(password: str) -> None:
    """Validate minimum password complexity and byte ceiling for credential updates."""
    validate_password_max_bytes(password)
    has_upper = any(ch.isupper() for ch in password)
    has_lower = any(ch.islower() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    if len(password) < 8 or not (has_upper and has_lower and has_digit):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "Password must be at least 8 characters and include uppercase, "
                "lowercase, and numeric characters."
            ),
        )


def revoke_user_tokens(username: str) -> int:
    """Invalidate all previously issued JWTs for `username` via generation bump."""
    with _revocation_lock:
        _USER_SESSION_GEN[username] += 1
        return _USER_SESSION_GEN[username]


def _current_user_session_gen(username: str) -> int:
    """Return active session generation counter for `username`."""
    with _revocation_lock:
        return _USER_SESSION_GEN.get(username, 0)


def create_access_token(username: str, role: str) -> str:
    """Create a signed JWT access token with `iss`, `aud`, `jti`, and `sgen`."""
    now = datetime.now(UTC)
    payload = {
        "sub": username,
        "role": role,
        "typ": "access",
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "jti": secrets.token_hex(16),
        "sgen": _current_user_session_gen(username),
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _decode_access_username(token: str) -> str:
    """Decode and validate an access JWT, verifying `exp`, `iat`, `iss`, `aud`, `jti`, and `sgen`."""
    payload = jwt.decode(
        token,
        JWT_SECRET,
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
        options={"require": ["exp", "iat", "iss", "aud"]},
    )
    if payload.get("typ", "access") != "access":
        raise jwt.InvalidTokenError("Invalid token type.")
    jti = str(payload.get("jti", ""))
    if _is_jti_revoked(jti):
        raise jwt.InvalidTokenError("Token has been revoked.")
    username = str(payload.get("sub", ""))
    if not username:
        raise jwt.InvalidTokenError("Missing subject.")
    token_sgen = int(payload.get("sgen", 0))
    if token_sgen < _current_user_session_gen(username):
        raise jwt.InvalidTokenError("User session has been revoked.")
    return username


def extract_request_token(
    request: Request,
    creds: HTTPAuthorizationCredentials | None,
) -> str | None:
    """Read JWT from Authorization Bearer header or httpOnly session cookie."""
    if creds is not None and creds.credentials:
        return creds.credentials
    return request.cookies.get("nidaan_session")


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer/cookie JWT and return active User."""
    token = extract_request_token(request, creds)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    try:
        username = _decode_access_username(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        ) from exc

    user = (
        db.query(User)
        .filter(User.username == username, User.is_active.is_(True))
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )
    return user


def get_optional_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """Return active User if a valid Bearer/cookie JWT is supplied, else None."""
    token = extract_request_token(request, creds)
    if not token:
        return None
    try:
        username = _decode_access_username(token)
    except jwt.PyJWTError:
        return None
    return (
        db.query(User)
        .filter(User.username == username, User.is_active.is_(True))
        .first()
    )


def official_department(user: User | None) -> str | None:
    """Return assigned department when user is a Department Official, else None."""
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
    ):
        return user.department
    return None


def enforce_department_scope(user: User, target_department: str | None) -> None:
    """Restrict Department Official mutations to their assigned department."""
    dept = official_department(user)
    if dept and target_department != dept:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted to your assigned department.",
        )


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Enforce backend role-based access control."""

    def _checker(user: User = Depends(get_current_user)) -> User:
        role_name = user.role.name if user.role else ""
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' is not authorised for this action.",
            )
        return user

    return _checker


def require_permissions(*required_permissions: str) -> Callable[[User], User]:
    """Enforce fine-grained RBAC permission checks on API endpoints."""

    def _checker(user: User = Depends(get_current_user)) -> User:
        role_name = user.role.name if user.role else ""
        granted = set(get_permissions_for_role(role_name))
        if not set(required_permissions).issubset(granted):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation.",
            )
        return user

    return _checker
