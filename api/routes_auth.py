"""Authentication, CAPTCHA, account lockout, and settings API routes."""

from __future__ import annotations

import base64
import secrets
import threading
import time
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.auth_utils import (
    create_access_token,
    extract_request_token,
    get_current_user,
    get_permissions_for_role,
    hash_password,
    official_department,
    require_roles,
    revoke_access_token,
    validate_password_max_bytes,
    validate_password_strength,
    verify_password,
)
from app.config import (
    ENV_NAME,
    JWT_ALGORITHM,
    JWT_EXPIRE_MINUTES,
    JWT_SECRET,
    RATE_LIMIT_PER_MIN,
    is_demo_mode,
)
from app.security import PostRateLimiter
from database.models import AuditLogModel, User
from database.session import get_db

router = APIRouter(prefix="/api", tags=["auth"])
_auth_bearer = HTTPBearer(auto_error=False)

MAX_FAILED_ATTEMPTS = 5
CAPTCHA_EXPIRE_MINUTES = 5

_login_rate_limiter = PostRateLimiter()
_captcha_rate_limiter = PostRateLimiter(max_per_minute=max(RATE_LIMIT_PER_MIN * 2, 120))
_captcha_lock = threading.Lock()
_backoff_lock = threading.Lock()
_CONSUMED_CAPTCHAS: dict[str, float] = {}
# Exponential backoff keyed by (normalized_account, client_ip) -> (failures, retry_after_monotonic)
_AUTH_BACKOFF: dict[tuple[str, str], tuple[int, float]] = {}
# Constant-time dummy bcrypt check to avoid timing-based username enumeration.
_DUMMY_BCRYPT_HASH = hash_password("NidaanTimingGuard!2026")


def _set_session_cookie(response: Response, token: str) -> None:
    """Set httpOnly SameSite=Lax session cookie alongside API Bearer compatibility."""
    response.set_cookie(
        key="nidaan_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=ENV_NAME.lower() == "production",
        max_age=JWT_EXPIRE_MINUTES * 60,
        path="/",
    )


def _backoff_cap_seconds() -> int:
    return 60 if is_demo_mode() else 300


@router.get("/auth/demo-config")
def get_demo_config() -> dict[str, object]:
    """Return whether demo mode is enabled; only expose demo cards when enabled."""
    if not is_demo_mode():
        return {"demo_mode": False, "profiles": []}
    return {
        "demo_mode": True,
        "profiles": [
            {
                "num": "1",
                "title_en": "Administrator",
                "title_hi": "प्रशासक",
                "subtitle_en": "Platform Governance & RBAC",
                "subtitle_hi": "मंच शासन एवं अधिकार",
                "username": "admin@nidaan.demo",
                "pass": "NidaanAdmin!2026",
            },
            {
                "num": "2",
                "title_en": "Department Official",
                "title_hi": "विभागीय अधिकारी",
                "subtitle_en": "Dept Investigation & Actions",
                "subtitle_hi": "विभागीय जांच एवं कार्रवाई",
                "username": "official@nidaan.demo",
                "pass": "NidaanOfficial!2026",
            },
            {
                "num": "3",
                "title_en": "Analyst",
                "title_hi": "विश्लेषक",
                "subtitle_en": "Data Upload & Pattern Analytics",
                "subtitle_hi": "डेटा अपलोड एवं पैटर्न विश्लेषण",
                "username": "analyst@nidaan.demo",
                "pass": "NidaanAnalyst!2026",
            },
        ],
    }


def _check_login_backoff(account_key: tuple[str, str]) -> None:
    """Reject attempts currently inside an active exponential backoff window."""
    now_mono = time.monotonic()
    with _backoff_lock:
        entry = _AUTH_BACKOFF.get(account_key)
        if entry is None:
            return
        failures, retry_until = entry
        if retry_until > now_mono:
            wait_sec = max(1, int(retry_until - now_mono) + 1)
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=(
                    f"Too many failed authentication attempts. "
                    f"Retry after {wait_sec} second(s)."
                ),
                headers={"Retry-After": str(wait_sec)},
            )


def _record_login_failure(
    account_key: tuple[str, str], db: Session, actor_hint: str
) -> None:
    """Record a failed attempt by (account, IP) with exponential backoff on >= 5 failures."""
    now_mono = time.monotonic()
    with _backoff_lock:
        prev_failures, _ = _AUTH_BACKOFF.get(account_key, (0, 0.0))
        failures = prev_failures + 1
        if failures >= MAX_FAILED_ATTEMPTS:
            delay = min(
                _backoff_cap_seconds(), 4 * (2 ** (failures - MAX_FAILED_ATTEMPTS))
            )
            _AUTH_BACKOFF[account_key] = (failures, now_mono + delay)
        else:
            delay = 0
            _AUTH_BACKOFF[account_key] = (failures, 0.0)

    if delay > 0:
        db.add(
            AuditLogModel(
                actor_username="auth-gateway",
                action="AUTH_BACKOFF",
                module="Security",
                entity_id=actor_hint[:120],
                changes_summary=f"Exponential auth backoff ({delay}s) after {failures} attempts.",
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=(
                f"Too many failed authentication attempts. "
                f"Retry after {delay} second(s)."
            ),
            headers={"Retry-After": str(delay)},
        )


def _clear_login_backoff(account_key: tuple[str, str]) -> None:
    """Clear tracked failures for `(account, client_ip)` after valid login."""
    with _backoff_lock:
        _AUTH_BACKOFF.pop(account_key, None)


class LoginRequest(BaseModel):
    """Login credentials + security CAPTCHA payload."""

    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6, max_length=72)
    captcha_token: str = Field(..., min_length=10)
    captcha_answer: str = Field(..., min_length=1, max_length=16)

    @field_validator("password")
    @classmethod
    def _check_login_password_bytes(_cls, value: str) -> str:
        return validate_password_max_bytes(value)


class UserResponse(BaseModel):
    """Safe user profile without password hash."""

    id: int
    username: str
    email: str
    full_name: str
    role: str
    department: str | None = None
    language_pref: str = "en"
    permissions: list[str] = Field(default_factory=list)


class PreferencesRequest(BaseModel):
    """User preferences update payload."""

    language_pref: str = Field(..., pattern="^(en|hi)$")


class ChangePasswordRequest(BaseModel):
    """Authenticated user password rotation payload."""

    current_password: str = Field(..., min_length=6, max_length=72)
    new_password: str = Field(..., min_length=8, max_length=72)

    @field_validator("current_password", "new_password")
    @classmethod
    def _check_password_bytes(_cls, value: str) -> str:
        return validate_password_max_bytes(value)


def _to_user_resp(user: User) -> UserResponse:
    role_name = user.role.name if user.role else "Analyst"
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=role_name,
        department=user.department,
        language_pref=user.language_pref,
        permissions=get_permissions_for_role(role_name),
    )


def _render_captcha_svg(code: str) -> str:
    """Render a clean SVG security CAPTCHA challenge as a base64 data URI."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="160" '
        'height="44" viewBox="0 0 160 44">'
        '<rect width="160" height="44" rx="6" fill="#0F2A4A"/>'
        '<line x1="8" y1="12" x2="152" y2="34" stroke="#14B8A6" '
        'stroke-width="1.5" opacity="0.5"/>'
        '<line x1="12" y1="36" x2="148" y2="10" stroke="#38BDF8" '
        'stroke-width="1.2" opacity="0.4"/>'
        '<text x="80" y="29" text-anchor="middle" font-family="monospace" '
        f'font-size="22" font-weight="bold" letter-spacing="6" '
        f'fill="#F8FAFC">{code}</text>'
        "</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def _verify_captcha(token: str, answer: str) -> bool:
    """Verify signed single-use CAPTCHA JWT and prevent replay."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return False
    if payload.get("typ") != "captcha":
        return False
    jti = str(payload.get("jti", ""))
    expected = str(payload.get("ans", "")).strip().upper()
    if not jti or not expected:
        return False
    now_ts = time.time()
    with _captcha_lock:
        expired = [k for k, exp_ts in _CONSUMED_CAPTCHAS.items() if exp_ts <= now_ts]
        for k in expired:
            del _CONSUMED_CAPTCHAS[k]
        if jti in _CONSUMED_CAPTCHAS:
            return False
        _CONSUMED_CAPTCHAS[jti] = float(
            payload.get("exp", now_ts + CAPTCHA_EXPIRE_MINUTES * 60)
        )
    return secrets.compare_digest(expected, answer.strip().upper())


@router.get("/auth/captcha")
def get_captcha(request: Request) -> dict[str, str]:
    """Generate single-use signed visual SVG CAPTCHA + non-visual logic alternative."""
    _captcha_rate_limiter.check(request)
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    code = "".join(secrets.choice(alphabet) for _ in range(5))
    num_a = secrets.randbelow(8) + 2
    num_b = secrets.randbelow(8) + 2
    alt_ans = str(num_a + num_b)
    now = datetime.now(UTC)
    exp = now + timedelta(minutes=CAPTCHA_EXPIRE_MINUTES)
    token = jwt.encode(
        {
            "ans": code,
            "typ": "captcha",
            "jti": secrets.token_hex(12),
            "exp": exp,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    alt_token = jwt.encode(
        {
            "ans": alt_ans,
            "typ": "captcha",
            "jti": secrets.token_hex(12),
            "exp": exp,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return {
        "captcha_token": token,
        "image_data_uri": _render_captcha_svg(code),
        "alt_token": alt_token,
        "alt_question": f"Accessibility question: What is {num_a} + {num_b}?",
        "alt_question_hi": f"सुलभता प्रश्न: {num_a} + {num_b} कितना होता है?",
    }


@router.post("/auth/login")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Authenticate user with single-use CAPTCHA and exponential IP+account backoff."""
    _login_rate_limiter.check(request)
    if not _verify_captcha(payload.captcha_token, payload.captcha_answer):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired security CAPTCHA. Please try again.",
        )

    client_ip = request.client.host if request.client else "unknown"
    normalized_login = payload.username.strip()
    account_key = (normalized_login.lower(), client_ip)
    _check_login_backoff(account_key)

    user = (
        db.query(User)
        .filter(
            (User.username == normalized_login) | (User.email == normalized_login),
            User.is_active.is_(True),
        )
        .first()
    )
    if user is None:
        verify_password(payload.password, _DUMMY_BCRYPT_HASH)
        _record_login_failure(account_key, db, account_key[0])
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    if not verify_password(payload.password, user.password_hash):
        _record_login_failure(account_key, db, user.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    _clear_login_backoff(account_key)
    user.failed_login_attempts = 0
    user.locked_until = None
    role_name = user.role.name if user.role else "Analyst"
    token = create_access_token(user.username, role_name)
    _set_session_cookie(response, token)
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="USER_LOGIN",
            module="Auth",
            entity_id=user.username,
            changes_summary=f"Signed in with role {role_name}.",
        )
    )
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _to_user_resp(user).model_dump(),
    }


@router.post("/auth/logout")
def logout(
    request: Request,
    response: Response,
    creds: HTTPAuthorizationCredentials | None = Depends(_auth_bearer),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Revoke active JWT, clear session cookie, and record user sign-out."""
    token = extract_request_token(request, creds)
    if token:
        revoke_access_token(token)
    response.delete_cookie(key="nidaan_session", path="/")
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="USER_LOGOUT",
            module="Auth",
            entity_id=user.username,
            changes_summary="Signed out and revoked active session token.",
        )
    )
    db.commit()
    return {"status": "logged_out"}


@router.post("/auth/refresh")
def refresh_token(
    request: Request,
    response: Response,
    creds: HTTPAuthorizationCredentials | None = Depends(_auth_bearer),
    user: User = Depends(get_current_user),
) -> dict[str, object]:
    """Rotate active session JWT by revoking the previous token and issuing a new one."""
    _login_rate_limiter.check(request)
    old_token = extract_request_token(request, creds)
    if old_token:
        revoke_access_token(old_token)
    role_name = user.role.name if user.role else "Analyst"
    new_token = create_access_token(user.username, role_name)
    _set_session_cookie(response, new_token)
    return {
        "access_token": new_token,
        "token_type": "bearer",
        "user": _to_user_resp(user).model_dump(),
    }


@router.post("/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    creds: HTTPAuthorizationCredentials | None = Depends(_auth_bearer),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Verify current password, enforce complexity rules, update hash, and rotate token."""
    _login_rate_limiter.check(request)
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect.",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="New password must differ from current password.",
        )
    validate_password_strength(payload.new_password)
    user.password_hash = hash_password(payload.new_password)
    old_token = extract_request_token(request, creds)
    if old_token:
        revoke_access_token(old_token)
    role_name = user.role.name if user.role else "Analyst"
    new_token = create_access_token(user.username, role_name)
    _set_session_cookie(response, new_token)
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="PASSWORD_CHANGED",
            module="Security",
            entity_id=user.username,
            changes_summary="Rotated account password and invalidated prior session token.",
        )
    )
    db.commit()
    return {
        "status": "password_updated",
        "access_token": new_token,
        "token_type": "bearer",
        "user": _to_user_resp(user).model_dump(),
    }


@router.get("/auth/me", response_model=UserResponse)
def auth_me(user: User = Depends(get_current_user)) -> UserResponse:
    """Return currently authenticated user profile."""
    return _to_user_resp(user)


@router.get("/auth/permissions")
def auth_permissions(user: User = Depends(get_current_user)) -> dict[str, object]:
    """Return effective role permissions and department scope for the caller."""
    role_name = user.role.name if user.role else "Analyst"
    return {
        "role": role_name,
        "department_scope": official_department(user),
        "permissions": get_permissions_for_role(role_name),
    }


@router.get("/settings/users", response_model=list[UserResponse])
def list_users(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[UserResponse]:
    """List platform users (Administrator only)."""
    return [_to_user_resp(u) for u in db.query(User).order_by(User.id).all()]


@router.patch("/settings/preferences", response_model=UserResponse)
def update_preferences(
    payload: PreferencesRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update user language preference."""
    user.language_pref = payload.language_pref
    db.commit()
    db.refresh(user)
    return _to_user_resp(user)
