"""Dashboard overview, Complaint Management, and CSV/Excel upload APIs."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
from collections import defaultdict
from datetime import UTC, datetime

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.auth_utils import get_optional_user, require_roles
from app.config import HMAC_SECRET
from core.redaction import redact_pii
from database.models import (
    AlertModel,
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    DatasetUpload,
    InterventionModel,
    IssueCaseModel,
    RepeatComplaintRelationship,
    RootCausePrediction,
    User,
)
from database.session import get_db

router = APIRouter(prefix="/api", tags=["complaints"])
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


def _parse_iso_date(value: str) -> datetime:
    """Parse an ISO-8601 date string or raise HTTP 400 on invalid input."""
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid date_from format. Expected ISO-8601 date (YYYY-MM-DD).",
        ) from exc


@router.get("/dashboard/overview")
def dashboard_overview(
    department: str | None = None,
    district: str | None = None,
    category: str | None = None,
    date_from: str | None = None,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return Overview Dashboard KPIs, charts, and summary panels."""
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
    total = len(rows)
    repeat_ids = {
        r.repeat_complaint_id for r in db.query(RepeatComplaintRelationship).all()
    }
    repeat_count = sum(1 for r in rows if r.complaint_id in repeat_ids)

    cases_q = db.query(IssueCaseModel)
    if department:
        cases_q = cases_q.filter(IssueCaseModel.department == department)
    if district:
        cases_q = cases_q.filter(IssueCaseModel.district == district)
    if category:
        cases_q = cases_q.filter(IssueCaseModel.service_category == category)
    cases = cases_q.order_by(IssueCaseModel.priority_score.desc()).all()

    high_priority = sum(1 for c in cases if c.priority_label in ("High", "Critical"))
    cis_rows = db.query(ClosureIntegrityRecord).filter(
        ClosureIntegrityRecord.suppressed.is_(False),
        ClosureIntegrityRecord.cis_score.is_not(None),
    )
    if department:
        cis_rows = cis_rows.filter(ClosureIntegrityRecord.department == department)
    cis_vals = [float(r.cis_score) for r in cis_rows.all() if r.cis_score is not None]
    avg_cis = round(sum(cis_vals) / len(cis_vals), 1) if cis_vals else None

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

    rc_counts: dict[str, int] = defaultdict(int)
    for rc in db.query(RootCausePrediction).all():
        rc_counts[rc.verified_cause or rc.predicted_cause] += 1

    all_rows = (
        rows
        if not (department or district or category or date_from)
        else db.query(Complaint).all()
    )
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
    q: str | None = None,
    department: str | None = None,
    district: str | None = None,
    category: str | None = None,
    status: str | None = None,
    date_from: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Paginated, filterable complaint listing (scoped for Department Official)."""
    query = db.query(Complaint)
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
    ):
        query = query.filter(Complaint.department == user.department)
    elif department:
        query = query.filter(Complaint.department == department)
    if district:
        query = query.filter(Complaint.district == district)
    if category:
        query = query.filter(Complaint.service_category == category)
    if status:
        query = query.filter(Complaint.status == status)
    if date_from:
        query = query.filter(Complaint.created_at >= _parse_iso_date(date_from))
    if q:
        like_q = f"%{q.strip()}%"
        query = query.filter(
            (Complaint.complaint_id.ilike(like_q))
            | (Complaint.text.ilike(like_q))
            | (Complaint.ward.ilike(like_q))
            | (Complaint.district.ilike(like_q))
        )

    total = query.count()
    items = (
        query.order_by(Complaint.created_at.desc())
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
def complaint_statistics(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return aggregate complaint counts by status and department."""
    rows = db.query(Complaint).all()
    by_status: dict[str, int] = defaultdict(int)
    by_dept: dict[str, int] = defaultdict(int)
    for r in rows:
        by_status[r.status] += 1
        by_dept[r.department] += 1
    return {
        "total": len(rows),
        "by_status": dict(by_status),
        "by_department": dict(by_dept),
    }


@router.get("/complaints/{complaint_id}")
def get_complaint_detail(
    complaint_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return detailed complaint view plus related complaints in same ward+service."""
    c = db.query(Complaint).filter(Complaint.complaint_id == complaint_id).first()
    if c is None:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
        and c.department != user.department
    ):
        raise HTTPException(
            status_code=403, detail="Access restricted to your assigned department."
        )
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
    file: UploadFile = File(...),
    user: User = Depends(require_roles("Analyst", "Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Upload CSV or Excel (.xlsx) complaints with PII redaction and validation."""
    filename = (file.filename or "").lower()
    if not filename.endswith((".csv", ".xlsx")):
        raise HTTPException(
            status_code=400, detail="Only .csv or .xlsx files are supported."
        )
    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 5 MB upload limit.")

    parsed_rows: list[dict[str, str]] = []
    if filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        parsed_rows = [
            {k.strip(): str(v or "").strip() for k, v in r.items()} for r in reader
        ]
    else:
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(h or "").strip() for h in next(rows_iter, [])]
        for row_vals in rows_iter:
            parsed_rows.append(
                {
                    headers[i]: str(v or "").strip()
                    for i, v in enumerate(row_vals)
                    if i < len(headers)
                }
            )

    inserted = 0
    redactions = 0
    for idx, r in enumerate(parsed_rows[:500]):
        cid = r.get("complaint_id") or f"UPL-{int(datetime.now(UTC).timestamp())}-{idx}"
        if db.query(Complaint).filter(Complaint.complaint_id == cid).first():
            continue
        txt = r.get("text") or r.get("description") or ""
        if len(txt) < 3:
            continue
        red = redact_pii(txt)
        redactions += red.total_redactions
        chash = hmac.new(
            HMAC_SECRET.encode("utf-8"),
            (r.get("complainant_hash") or cid).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()[:16]
        db.add(
            Complaint(
                complaint_id=cid[:64],
                created_at=datetime.now(UTC),
                district=r.get("district", "Synthetic District North")[:128],
                ward=r.get("ward", "SYN-W01")[:64],
                department=r.get("department", "Public Health Engineering")[:128],
                service_category=r.get("service_category", r.get("category", "water"))[
                    :64
                ],
                text=red.redacted_text,
                language=r.get("language", "en")[:16],
                complainant_hash=chash,
                status=r.get("status", "OPEN")[:32],
                closure_type=r.get("closure_type", "PENDING")[:32],
                closure_remark=redact_pii(r.get("closure_remark", "")).redacted_text,
                is_synthetic=True,
            )
        )
        inserted += 1

    db.add(
        DatasetUpload(
            filename=filename,
            uploaded_by=user.username,
            total_rows=len(parsed_rows),
            processed_rows=inserted,
            failed_rows=max(0, len(parsed_rows) - inserted),
            pii_redactions=redactions,
            status="Completed",
        )
    )
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="COMPLAINTS_UPLOADED",
            module="Complaints",
            entity_id=filename,
            changes_summary=f"Uploaded {inserted} records; PII redactions={redactions}.",
        )
    )
    db.commit()
    return {"inserted": inserted, "pii_redactions": redactions, "filename": filename}
