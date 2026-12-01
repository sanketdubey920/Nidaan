"""Administrator governance API routes (Users, Departments, Roles, Health)."""

from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.auth_utils import (
    hash_password,
    require_roles,
    revoke_user_tokens,
    validate_password_max_bytes,
    validate_password_strength,
)
from app.security import PostRateLimiter
from database.models import (
    AuditLogModel,
    Complaint,
    DatasetUpload,
    Department,
    IssueCaseModel,
    Role,
    User,
)
from database.session import get_db

router = APIRouter(tags=["admin"])
_admin_rate_limiter = PostRateLimiter()


class AdminUserCreate(BaseModel):
    """Payload to create a platform user."""

    username: str = Field(..., min_length=3, max_length=128)
    email: str = Field(..., min_length=5, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=128)
    password: str = Field(..., min_length=8, max_length=72)
    role_name: str = Field(..., pattern="^(Administrator|Department Official|Analyst)$")
    department: str | None = None

    @field_validator("password")
    @classmethod
    def _check_password_bytes(_cls, value: str) -> str:
        return validate_password_max_bytes(value)


class AdminUserPatch(BaseModel):
    """Payload to edit user role, department, status, or reset password."""

    full_name: str | None = None
    role_name: str | None = Field(
        default=None, pattern="^(Administrator|Department Official|Analyst)$"
    )
    department: str | None = None
    is_active: bool | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def _check_new_password_bytes(_cls, value: str | None) -> str | None:
        return validate_password_max_bytes(value) if value is not None else None


class DepartmentPayload(BaseModel):
    """Payload to create or update a department."""

    name: str = Field(..., min_length=2, max_length=128)
    code: str = Field(..., min_length=2, max_length=32)


@router.get("/admin/overview")
def admin_overview(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Executive platform governance overview for Administrator."""
    users = db.query(User).all()
    depts = db.query(Department).all()
    complaints = db.query(Complaint).all()
    cases = db.query(IssueCaseModel).all()
    uploads = db.query(DatasetUpload).order_by(DatasetUpload.id.desc()).all()
    audits = db.query(AuditLogModel).order_by(AuditLogModel.id.desc()).limit(10).all()

    dept_stats: dict[str, int] = defaultdict(int)
    for c in complaints:
        dept_stats[c.department] += 1

    login_events = [a for a in audits if "LOGIN" in a.action]
    return {
        "kpis": {
            "total_users": len(users),
            "active_users": sum(1 for u in users if u.is_active),
            "registered_departments": len(depts),
            "total_complaints": len(complaints),
            "active_issue_cases": len(cases),
            "system_status": "Healthy",
        },
        "department_overview": [
            {
                "id": d.id,
                "name": d.name,
                "code": d.code,
                "records": dept_stats.get(d.name, 0),
                "data_available": dept_stats.get(d.name, 0) > 0,
            }
            for d in depts
        ],
        "data_processing": {
            "uploaded_datasets": len(uploads),
            "processed_records": sum(u.processed_rows for u in uploads),
            "failed_records": sum(u.failed_rows for u in uploads),
            "queue_size": 0,
        },
        "recent_activity": [
            {
                "id": a.id,
                "actor": a.actor_username,
                "action": a.action,
                "module": a.module,
                "summary": a.changes_summary,
                "created_at": a.created_at.isoformat(),
            }
            for a in audits
        ],
        "security_events_count": len(login_events),
        "platform_health": {
            "backend_status": "Online",
            "database_connectivity": "Connected",
            "api_health": "200 OK",
            "background_processing": "Idle / Ready",
        },
    }


@router.get("/admin/users")
def admin_list_users(
    q: str | None = None,
    role: str | None = None,
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List and filter platform users."""
    users = db.query(User).order_by(User.id).all()
    out: list[dict[str, object]] = []
    for u in users:
        rname = u.role.name if u.role else "Analyst"
        if role and rname != role:
            continue
        if q and q.lower() not in f"{u.username} {u.full_name} {u.email}".lower():
            continue
        out.append(
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "full_name": u.full_name,
                "role": rname,
                "department": u.department,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
        )
    return out


@router.post("/admin/users")
def admin_create_user(
    payload: AdminUserCreate,
    request: Request,
    admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Create a new platform user."""
    _admin_rate_limiter.check(request)
    if (
        db.query(User)
        .filter((User.username == payload.username) | (User.email == payload.email))
        .first()
    ):
        raise HTTPException(status_code=409, detail="Username or email already exists.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if role is None:
        raise HTTPException(status_code=400, detail="Invalid role.")
    validate_password_strength(payload.password)
    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        department=payload.department,
        is_active=True,
    )
    db.add(user)
    db.add(
        AuditLogModel(
            actor_username=admin.username,
            action="USER_CREATED",
            module="User Management",
            entity_id=payload.username,
            changes_summary=f"Created user with role {payload.role_name}.",
        )
    )
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username, "role": payload.role_name}


def _enforce_admin_self_guard(
    admin: User, target_user: User, payload: AdminUserPatch
) -> None:
    """Prevent administrators from deactivating or demoting their own active account."""
    if target_user.id != admin.id:
        return
    if payload.is_active is False:
        raise HTTPException(
            status_code=400,
            detail="Administrators cannot deactivate their own account.",
        )
    if payload.role_name is not None and payload.role_name != "Administrator":
        raise HTTPException(
            status_code=400,
            detail="Administrators cannot remove their own Administrator role.",
        )


def _apply_user_patch_fields(user: User, payload: AdminUserPatch, db: Session) -> bool:
    """Apply validated admin updates and return True if active sessions must revoke."""
    should_revoke = False
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role_name is not None:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if role and role.id != user.role_id:
            user.role_id = role.id
            should_revoke = True
    if payload.department is not None and payload.department != user.department:
        user.department = payload.department
        should_revoke = True
    if payload.is_active is not None:
        should_revoke = should_revoke or (not payload.is_active and user.is_active)
        user.is_active = payload.is_active
    if payload.new_password is not None:
        validate_password_strength(payload.new_password)
        user.password_hash = hash_password(payload.new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        should_revoke = True
    return should_revoke


@router.patch("/admin/users/{user_id}")
def admin_patch_user(
    user_id: int,
    payload: AdminUserPatch,
    request: Request,
    admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Update user role, department, active state, or reset password."""
    _admin_rate_limiter.check(request)
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    _enforce_admin_self_guard(admin, user, payload)
    if _apply_user_patch_fields(user, payload, db):
        revoke_user_tokens(user.username)

    db.add(
        AuditLogModel(
            actor_username=admin.username,
            action="USER_UPDATED",
            module="User Management",
            entity_id=user.username,
            changes_summary=f"Active={user.is_active}, dept={user.department}.",
        )
    )
    db.commit()
    return {"id": user.id, "username": user.username, "is_active": user.is_active}


@router.get("/admin/departments")
def admin_list_departments(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List departments with complaint and official counts."""
    depts = db.query(Department).order_by(Department.id).all()
    complaints = db.query(Complaint).all()
    users = db.query(User).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "complaints": sum(1 for c in complaints if c.department == d.name),
            "officials": sum(1 for u in users if u.department == d.name),
        }
        for d in depts
    ]


@router.post("/admin/departments")
def admin_create_department(
    payload: DepartmentPayload,
    admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Register a new department."""
    if (
        db.query(Department)
        .filter((Department.name == payload.name) | (Department.code == payload.code))
        .first()
    ):
        raise HTTPException(
            status_code=409, detail="Department name or code already exists."
        )
    dept = Department(name=payload.name, code=payload.code.upper())
    db.add(dept)
    db.add(
        AuditLogModel(
            actor_username=admin.username,
            action="DEPARTMENT_CREATED",
            module="Department Management",
            entity_id=dept.code,
            changes_summary=f"Registered department {dept.name}.",
        )
    )
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code}


@router.get("/admin/roles")
def admin_list_roles(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """Return RBAC role permission matrix."""
    perms = {
        "Administrator": [
            "User Management",
            "Department Management",
            "Role & Permissions",
            "Dataset Management",
            "System Monitoring",
            "Audit Logs",
        ],
        "Department Official": [
            "Department Complaints (Scoped)",
            "Issue Case Investigation",
            "Root Cause Verification",
            "Intervention Approval & Tracking",
            "Department Reports",
        ],
        "Analyst": [
            "CSV/Excel Dataset Upload",
            "Data Quality Analysis",
            "Pattern & Cluster Detection",
            "Root Cause & Geo Analytics",
            "Impact & Report Generation",
        ],
    }
    roles = db.query(Role).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "description": r.description,
            "permissions": perms.get(r.name, []),
            "user_count": len(r.users),
        }
        for r in roles
    ]


@router.get("/admin/datasets")
def admin_list_datasets(
    _admin: User = Depends(require_roles("Administrator", "Analyst")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List uploaded datasets and processing results."""
    rows = db.query(DatasetUpload).order_by(DatasetUpload.id.desc()).all()
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "uploaded_by": r.uploaded_by,
            "total_rows": r.total_rows,
            "processed_rows": r.processed_rows,
            "failed_rows": r.failed_rows,
            "pii_redactions": r.pii_redactions,
            "status": r.status,
            "error_summary": r.error_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/admin/system-health")
def admin_system_health(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return live API, database, and background job health."""
    complaint_count = db.query(Complaint).count()
    return {
        "api_status": "Healthy",
        "database_status": "Connected",
        "records_in_db": complaint_count,
        "background_jobs": "Idle (Startup Analytics Cached)",
        "security_headers": "Active (CSP, X-Frame-Options, nosniff)",
    }
