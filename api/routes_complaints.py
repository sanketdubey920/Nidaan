"""Dashboard overview, Complaint Management, and CSV/Excel upload APIs."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, Request, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth_utils import (
    enforce_department_scope,
    get_optional_user,
    official_department,
    require_roles,
)
from app.config import MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES
from app.security import PostRateLimiter
from database.models import (
    AlertModel,
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    InterventionModel,
    IssueCaseModel,
    RepeatComplaintRelationship,
    RootCausePrediction,
    User,
)
from database.query_utils import escape_like, resolve_sort_order
from database.session import get_db
from services.upload_service import (
    ingest_complaint_rows,
    parse_uploaded_complaints,
    read_bounded_upload,
    sanitize_upload_filename,
    validate_upload_mime,
)

router = APIRouter(prefix="/api", tags=["complaints"])
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
_upload_rate_limiter = PostRateLimiter()
_COMPLAINT_SORT_COLUMNS = {
    "created_at": Complaint.created_at,
    "complaint_id": Complaint.complaint_id,
    "department": Complaint.department,
    "district": Complaint.district,
    "status": Complaint.status,
}


def _parse_iso_date(value: str) -> datetime:
    """Parse an ISO-8601 date string or raise HTTP 400 on invalid input."""
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid date_from format. Expected ISO-8601 date (YYYY-MM-DD).",
        ) from exc


def _query_filtered_overview_rows(
    db: Session,
    department: str | None,
    district: str | None,
    category: str | None,
    date_from: str | None,
) -> tuple[list[Complaint], list[Complaint], list[IssueCaseModel]]:
    """Query filtered complaints, unfiltered filter-option source, and matching cases."""
    q = db.query(Complaint)
    if department:
        q = q.filter(Complaint.department == department)
    if district:
        q = q.filter(Complaint.district == district)
    if category:
        q = q.filter(Complaint.service_category == category)
    if date_from:
        q = q.filter(Complaint.created_at >= _parse_iso_date(date_from))
    rows = q.all()

    cases_q = db.query(IssueCaseModel)
    if department:
        cases_q = cases_q.filter(IssueCaseModel.department == department)
    if district:
        cases_q = cases_q.filter(IssueCaseModel.district == district)
    if category:
        cases_q = cases_q.filter(IssueCaseModel.service_category == category)
    cases = cases_q.order_by(IssueCaseModel.priority_score.desc()).all()

    all_rows = (
        rows
        if not (department or district or category or date_from)
        else db.query(Complaint).all()
    )
    return rows, all_rows, cases


def _aggregate_overview_series(rows: list[Complaint], repeat_ids: set[str]) -> tuple[
    dict[str, dict[str, int]],
    dict[str, int],
    dict[str, dict[str, int]],
]:
    """Compute weekly, department, and district aggregations for the overview API."""
    weekly: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "repeats": 0})
    dept_counts: dict[str, int] = defaultdict(int)
    dist_counts: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "repeats": 0}
    )
    for r in rows:
        wk = r.created_at.strftime("%Y-W%W")
        weekly[wk]["total"] += 1
        dept_counts[r.department] += 1
        dist_counts[r.district]["total"] += 1
        if r.complaint_id in repeat_ids:
            weekly[wk]["repeats"] += 1
            dist_counts[r.district]["repeats"] += 1
    return weekly, dept_counts, dist_counts


@router.get("/dashboard/overview")
def dashboard_overview(
    department: str | None = Query(default=None, max_length=128),
    district: str | None = Query(default=None, max_length=128),
    category: str | None = Query(default=None, max_length=64),
    date_from: str | None = Query(default=None, max_length=32),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return Overview Dashboard KPIs, charts, and summary panels."""
    if user and department:
        enforce_department_scope(user, department)
    effective_dept = official_department(user) or department
    rows, all_rows, cases = _query_filtered_overview_rows(
        db, effective_dept, district, category, date_from
    )
    total = len(rows)
    repeat_ids = {
        r.repeat_complaint_id for r in db.query(RepeatComplaintRelationship).all()
    }
    repeat_count = sum(1 for r in rows if r.complaint_id in repeat_ids)
    high_priority = sum(1 for c in cases if c.priority_label in ("High", "Critical"))

    cis_rows = db.query(ClosureIntegrityRecord).filter(
        ClosureIntegrityRecord.suppressed.is_(False),
        ClosureIntegrityRecord.cis_score.is_not(None),
    )
    if effective_dept:
        cis_rows = cis_rows.filter(ClosureIntegrityRecord.department == effective_dept)
    cis_vals = [float(r.cis_score) for r in cis_rows.all() if r.cis_score is not None]
    avg_cis = round(sum(cis_vals) / len(cis_vals), 1) if cis_vals else None

    weekly, dept_counts, dist_counts = _aggregate_overview_series(rows, repeat_ids)
    rc_counts: dict[str, int] = defaultdict(int)
    for rc in db.query(RootCausePrediction).all():
        rc_counts[rc.verified_cause or rc.predicted_cause] += 1

    alerts = db.query(AlertModel).filter(AlertModel.status == "Active").limit(4).all()
    interventions = (
        db.query(InterventionModel)
        .filter(InterventionModel.status.in_(["Pending Approval", "In Progress"]))
        .limit(4)
        .all()
    )
    audits = db.query(AuditLogModel).order_by(AuditLogModel.id.desc()).limit(5).all()

    return {
        "kpis": {
            "total_complaints": total,
            "repeat_complaints": repeat_count,
            "active_issue_cases": len(cases),
            "high_priority_issues": high_priority,
            "closure_integrity_score": avg_cis,
        },
        "trends": [
            {"week": k, "total": v["total"], "repeats": v["repeats"]}
            for k, v in sorted(weekly.items())[-12:]
        ],
        "root_cause_distribution": [
            {"cause": k, "count": v} for k, v in sorted(rc_counts.items())
        ],
        "department_complaints": [
            {"department": k, "count": v} for k, v in sorted(dept_counts.items())
        ],
        "district_summary": [
            {
                "district": k,
                "complaints": v["total"],
                "repeat_rate": (
                    round(v["repeats"] / v["total"], 3) if v["total"] else 0.0
                ),
            }
            for k, v in sorted(dist_counts.items())
        ],
        "recent_issue_cases": [
            {
                "issue_id": c.issue_id,
                "title": c.title,
                "district": c.district,
                "department": c.department,
                "priority_score": c.priority_score,
                "status": c.status,
            }
            for c in cases[:5]
        ],
        "critical_alerts": [
            {
                "id": a.id,
                "title": a.title,
                "location": a.location,
                "severity": a.severity,
            }
            for a in alerts
        ],
        "pending_interventions": [
            {
                "id": iv.id,
                "title": iv.recommended_action[:80],
                "department": iv.department,
                "status": iv.status,
            }
            for iv in interventions
        ],
        "latest_activities": [
            {
                "id": al.id,
                "action": al.action,
                "module": al.module,
                "created_at": al.created_at.isoformat(),
            }
            for al in audits
        ],
        "filter_options": {
            "departments": sorted({r.department for r in all_rows}),
            "districts": sorted({r.district for r in all_rows}),
            "categories": sorted({r.service_category for r in all_rows}),
        },
    }


@router.get("/complaints")
def list_complaints(
    q: str | None = Query(default=None, max_length=128),
    department: str | None = Query(default=None, max_length=128),
    district: str | None = Query(default=None, max_length=128),
    category: str | None = Query(default=None, max_length=64),
    status: str | None = Query(default=None, max_length=64),
    date_from: str | None = Query(default=None, max_length=32),
    sort_by: str | None = Query(default=None, max_length=32),
    sort_dir: str | None = Query(default="desc", max_length=8),
    page: int = Query(default=1, ge=1, le=10000),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Paginated, filterable complaint listing (scoped for Department Official)."""
    if user and department:
        enforce_department_scope(user, department)
    effective_dept = official_department(user) or department
    query = db.query(Complaint)
    if effective_dept:
        query = query.filter(Complaint.department == effective_dept)
    if district:
        query = query.filter(Complaint.district == district)
    if category:
        query = query.filter(Complaint.service_category == category)
    if status:
        query = query.filter(Complaint.status == status)
    if date_from:
        query = query.filter(Complaint.created_at >= _parse_iso_date(date_from))
    if q and q.strip():
        like_q = escape_like(q)
        query = query.filter(
            (Complaint.complaint_id.ilike(like_q, escape="\\"))
            | (Complaint.text.ilike(like_q, escape="\\"))
            | (Complaint.ward.ilike(like_q, escape="\\"))
            | (Complaint.district.ilike(like_q, escape="\\"))
        )

    order_expr = resolve_sort_order(
        sort_by,
        sort_dir,
        _COMPLAINT_SORT_COLUMNS,
        default_key="created_at",
        default_dir="desc",
    )
    total = query.count()
    items = (
        query.order_by(order_expr)
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "complaint_id": c.complaint_id,
                "department": c.department,
                "district": c.district,
                "category": c.service_category,
                "submission_date": c.created_at.date().isoformat(),
                "status": c.status,
                "closure_type": c.closure_type,
                "location": c.ward,
                "text": c.text,
            }
            for c in items
        ],
    }


@router.get("/complaints/statistics")
def complaint_statistics(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return aggregate complaint counts by status and department via SQL GROUP BY."""
    dept = official_department(user)
    status_q = db.query(Complaint.status, func.count(Complaint.id))
    dept_q = db.query(Complaint.department, func.count(Complaint.id))
    if dept:
        status_q = status_q.filter(Complaint.department == dept)
        dept_q = dept_q.filter(Complaint.department == dept)
    by_status = {str(k): int(v) for k, v in status_q.group_by(Complaint.status).all()}
    by_dept = {str(k): int(v) for k, v in dept_q.group_by(Complaint.department).all()}
    return {
        "total": sum(by_status.values()),
        "by_status": by_status,
        "by_department": by_dept,
    }


@router.get("/complaints/{complaint_id}")
def get_complaint_detail(
    complaint_id: str = Path(..., min_length=2, max_length=64),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return detailed complaint view plus related complaints in same ward+service."""
    c = db.query(Complaint).filter(Complaint.complaint_id == complaint_id).first()
    if c is None:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    if user:
        enforce_department_scope(user, c.department)
    related = (
        db.query(Complaint)
        .filter(
            Complaint.ward == c.ward,
            Complaint.service_category == c.service_category,
            Complaint.complaint_id != c.complaint_id,
        )
        .limit(5)
        .all()
    )
    return {
        "complaint_id": c.complaint_id,
        "description": c.text,
        "category": c.service_category,
        "department": c.department,
        "district": c.district,
        "location": c.ward,
        "submission_date": c.created_at.isoformat(),
        "resolution_date": c.closed_at.isoformat() if c.closed_at else None,
        "status": c.status,
        "closure_type": c.closure_type,
        "closure_remarks": c.closure_remark,
        "is_synthetic": c.is_synthetic,
        "related_complaints": [
            {
                "complaint_id": r.complaint_id,
                "submission_date": r.created_at.date().isoformat(),
                "status": r.status,
                "text": r.text[:120],
            }
            for r in related
        ],
    }


@router.post("/complaints/upload")
async def upload_complaints(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(require_roles("Analyst", "Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Upload CSV or Excel (.xlsx) complaints with PII redaction and validation."""
    _upload_rate_limiter.check(request)
    filename = sanitize_upload_filename(file.filename)
    validate_upload_mime(filename, file.content_type)
    raw = await read_bounded_upload(file, MAX_UPLOAD_BYTES)

    parsed_rows = parse_uploaded_complaints(
        filename=filename,
        raw=raw,
        max_uncompressed_bytes=MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES,
    )
    summary = ingest_complaint_rows(
        db=db,
        parsed_rows=parsed_rows,
        filename=filename,
        actor_username=user.username,
    )
    return {
        "inserted": summary.inserted,
        "pii_redactions": summary.pii_redactions,
        "filename": summary.filename,
    }
