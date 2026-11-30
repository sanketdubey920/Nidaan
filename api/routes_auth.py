"""Authentication, security CAPTCHA, 5-attempt 3-hour lockout, and user/settings API routes."""

from __future__ import annotations

import base64
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth_utils import (
    JWT_ALGORITHM,
    JWT_SECRET,
    create_access_token,
    get_current_user,
    require_roles,
    verify_password,
)
from database.models import AuditLogModel, User
from database.session import get_db

router = APIRouter(prefix="/api", tags=["auth"])

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_HOURS = 3
CAPTCHA_EXPIRE_MINUTES = 5


class LoginRequest(BaseModel):
    """Login credentials + security CAPTCHA payload."""

    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6, max_length=128)
    captcha_token: str = Field(..., min_length=10)
    captcha_answer: str = Field(..., min_length=1, max_length=16)


class UserResponse(BaseModel):
    """Safe user profile without password hash."""

    id: int
    username: str
    email: str
    full_name: str
    role: str
    department: str | None = None
    language_pref: str = "en"


class PreferencesRequest(BaseModel):
    """User preferences update payload."""

    language_pref: str = Field(..., pattern="^(en|hi)$")


def _to_user_resp(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "Analyst",
        department=user.department,
        language_pref=user.language_pref,
    )


def _render_captcha_svg(code: str) -> str:
    """Render a clean SVG security CAPTCHA challenge as a base64 data URI."""
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="160" height="44" viewBox="0 0 160 44">'
        f'<rect width="160" height="44" rx="6" fill="#0F2A4A"/>'
        f'<line x1="8" y1="12" x2="152" y2="34" stroke="#14B8A6" stroke-width="1.5" opacity="0.5"/>'
        f'<line x1="12" y1="36" x2="148" y2="10" stroke="#38BDF8" stroke-width="1.2" opacity="0.4"/>'
        f'<text x="80" y="29" text-anchor="middle" font-family="monospace" font-size="22" '
        f'font-weight="bold" letter-spacing="6" fill="#F8FAFC">{code}</text>'
        f"</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def _verify_captcha(token: str, answer: str) -> bool:
    """Verify signed CAPTCHA JWT against user-provided answer."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return False
    expected = str(payload.get("ans", "")).strip().upper()
    return bool(expected) and secrets.compare_digest(expected, answer.strip().upper())


@router.get("/auth/captcha")
def get_captcha() -> dict[str, str]:
    """Generate a signed 5-character security CAPTCHA challenge."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    code = "".join(secrets.choice(alphabet) for _ in range(5))
    now = datetime.now(UTC)
    token = jwt.encode(
        {"ans": code, "exp": now + timedelta(minutes=CAPTCHA_EXPIRE_MINUTES)},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return {
        "captcha_token": token,
        "image_data_uri": _render_captcha_svg(code),
    }


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> dict[str, object]:
    """Authenticate user with CAPTCHA verification and 5-attempt / 3-hour lockout."""
    if not _verify_captcha(payload.captcha_token, payload.captcha_answer):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired security CAPTCHA. Please try again.",
        )

    user = (
        db.query(User)
        .filter(
            (User.username == payload.username) | (User.email == payload.username),
            User.is_active.is_(True),
        )
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    now = datetime.now(UTC)
    if user.locked_until is not None:
        locked_until = (
            user.locked_until.replace(tzinfo=UTC)
            if user.locked_until.tzinfo is None
            else user.locked_until
        )
        if locked_until > now:
            mins_left = max(1, int((locked_until - now).total_seconds() // 60))
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account locked after {MAX_FAILED_ATTEMPTS} wrong attempts. Try again in {mins_left} minute(s) (3-hour lockout).",
            )
        user.failed_login_attempts = 0
        user.locked_until = None

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = now + timedelta(hours=LOCKOUT_HOURS)
            db.add(
                AuditLogModel(
                    actor_username=user.username,
                    action="ACCOUNT_LOCKED",
                    module="Security",
                    entity_id=user.username,
                    changes_summary=f"Locked for {LOCKOUT_HOURS} hours after {MAX_FAILED_ATTEMPTS} failed login attempts.",
                )
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Too many failed password attempts ({MAX_FAILED_ATTEMPTS}). Account locked for {LOCKOUT_HOURS} hours.",
            )
        remaining = MAX_FAILED_ATTEMPTS - user.failed_login_attempts
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid username or password. {remaining} attempt(s) remaining before 3-hour lockout.",
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    role_name = user.role.name if user.role else "Analyst"
    token = create_access_token(user.username, role_name)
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
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict[str, str]:
    """Record user sign-out in audit log."""
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="USER_LOGOUT",
            module="Auth",
            entity_id=user.username,
            changes_summary="Signed out.",
        )
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/auth/me", response_model=UserResponse)
def auth_me(user: User = Depends(get_current_user)) -> UserResponse:
    """Return currently authenticated user profile."""
    return _to_user_resp(user)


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
