"""Service helpers for validating, parsing, sanitizing, and storing uploaded complaints."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import re
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import PurePosixPath, PureWindowsPath

import openpyxl
from fastapi import HTTPException, UploadFile
from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy.orm import Session

from app.config import (
    HMAC_SECRET,
    MAX_UPLOAD_ZIP_MEMBERS,
    MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES,
)
from core.redaction import redact_pii
from database.models import AuditLogModel, Complaint, DatasetUpload

MAX_UPLOAD_ROWS_PER_BATCH = 500
MAX_UPLOAD_COLUMNS = 50
MAX_CELL_CHARS = 4000
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_ALLOWED_CSV_MIMES = {
    "text/csv",
    "application/csv",
    "text/plain",
    "application/vnd.ms-excel",
    "application/octet-stream",
}
_ALLOWED_XLSX_MIMES = {
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",
    "application/zip",
}


def validate_upload_mime(filename: str, content_type: str | None) -> None:
    """Enforce MIME allow-list matching the validated upload extension."""
    if not content_type:
        return
    mime = content_type.split(";")[0].strip().lower()
    allowed = _ALLOWED_CSV_MIMES if filename.endswith(".csv") else _ALLOWED_XLSX_MIMES
    if mime not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported upload MIME type '{mime}' for {filename}.",
        )


@dataclass(frozen=True)
class UploadSummary:
    """Summary metrics returned after ingesting a complaint batch."""

    inserted: int
    pii_redactions: int
    filename: str


async def read_bounded_upload(
    file: UploadFile,
    max_bytes: int,
    chunk_size: int = 65536,
) -> bytes:
    """Stream an upload in fixed chunks and abort immediately past `max_bytes`."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=413, detail="File exceeds 5 MB upload limit."
            )
        chunks.append(chunk)
    return b"".join(chunks)


def sanitize_upload_filename(raw_name: str | None) -> str:
    """Strip path traversal segments and enforce a safe `.csv`/`.xlsx` filename."""
    candidate = (raw_name or "").replace("\x00", "").strip()
    if ".." in candidate.replace("\\", "/").split("/"):
        raise HTTPException(
            status_code=400, detail="Invalid filename containing path traversal."
        )
    base = PureWindowsPath(PurePosixPath(candidate).name).name
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._").lower()
    if not cleaned.endswith((".csv", ".xlsx")):
        raise HTTPException(
            status_code=400, detail="Only .csv or .xlsx files are supported."
        )
    return cleaned[:128]


def sanitize_csv_cell(value: str) -> str:
    """Neutralize spreadsheet formula injection characters and bound cell length."""
    text = value.strip()[:MAX_CELL_CHARS]
    if text and text[0] in _FORMULA_PREFIXES:
        return f"'{text}"
    return text


def parse_csv_bytes(raw: bytes) -> list[dict[str, str]]:
    """Decode and parse uploaded CSV bytes safely after binary/NUL screening."""
    if b"\x00" in raw:
        raise HTTPException(
            status_code=400, detail="Binary or NUL bytes are not allowed in CSV files."
        )
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400, detail="CSV file must be valid UTF-8 encoded text."
        ) from exc
    reader = csv.DictReader(io.StringIO(decoded))
    if reader.fieldnames and len(reader.fieldnames) > MAX_UPLOAD_COLUMNS:
        raise HTTPException(
            status_code=400,
            detail=f"CSV exceeds maximum {MAX_UPLOAD_COLUMNS} columns.",
        )
    return [
        {str(k).strip(): sanitize_csv_cell(str(v or "")) for k, v in r.items() if k}
        for r in reader
    ]


def _validate_xlsx_zip_archive(raw: bytes, max_uncompressed_bytes: int) -> None:
    """Verify OOXML magic bytes, member count, Zip-Slip paths, and ZIP-bomb cap."""
    if not raw.startswith(b"PK\x03\x04"):
        raise HTTPException(
            status_code=400, detail="Invalid .xlsx file header signature."
        )
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_UPLOAD_ZIP_MEMBERS:
                raise HTTPException(
                    status_code=413, detail="Archive contains too many entries."
                )
            total_uncompressed = 0
            names: list[str] = []
            for info in infos:
                norm = info.filename.replace("\\", "/")
                if norm.startswith("/") or ".." in norm.split("/"):
                    raise HTTPException(
                        status_code=400,
                        detail="Unsafe archive path entry in .xlsx file.",
                    )
                total_uncompressed += info.file_size
                names.append(norm)
            if total_uncompressed > max_uncompressed_bytes:
                raise HTTPException(
                    status_code=413,
                    detail="Expanded spreadsheet exceeds safe 20 MB limit.",
                )
            if "[Content_Types].xml" not in names or not any(
                n.startswith("xl/") for n in names
            ):
                raise HTTPException(
                    status_code=400, detail="Archive is not a valid Excel workbook."
                )
    except zipfile.BadZipFile as exc:
        raise HTTPException(
            status_code=400, detail="Corrupted or invalid .xlsx archive."
        ) from exc


def parse_xlsx_bytes(
    raw: bytes,
    max_uncompressed_bytes: int = MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES,
) -> list[dict[str, str]]:
    """Validate ZIP security bounds and parse uploaded Excel (.xlsx) rows safely."""
    _validate_xlsx_zip_archive(raw, max_uncompressed_bytes=max_uncompressed_bytes)

    wb = None
    try:
        wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [
            str(h or "").strip() for h in next(rows_iter, [])[:MAX_UPLOAD_COLUMNS]
        ]
        return [
            {
                headers[i]: sanitize_csv_cell(str(v or ""))
                for i, v in enumerate(row_vals)
                if i < len(headers) and headers[i]
            }
            for row_vals in rows_iter
        ]
    except (InvalidFileException, ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=400, detail="Unable to parse Excel workbook structure."
        ) from exc
    finally:
        if wb is not None:
            wb.close()


def parse_uploaded_complaints(
    filename: str,
    raw: bytes,
    max_uncompressed_bytes: int = MAX_UPLOAD_ZIP_UNCOMPRESSED_BYTES,
) -> list[dict[str, str]]:
    """Parse uploaded CSV or XLSX bytes according to validated file extension."""
    if filename.endswith(".csv"):
        return parse_csv_bytes(raw)
    return parse_xlsx_bytes(raw, max_uncompressed_bytes=max_uncompressed_bytes)


def _compute_complainant_hash(raw_identifier: str) -> str:
    """Derive a truncated HMAC-SHA256 hash without exposing raw identifiers."""
    return hmac.new(
        HMAC_SECRET.encode("utf-8"),
        raw_identifier.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:16]


def ingest_complaint_rows(
    db: Session,
    parsed_rows: list[dict[str, str]],
    filename: str,
    actor_username: str,
) -> UploadSummary:
    """Persist deduplicated, PII-redacted complaint rows plus dataset & audit logs."""
    candidate_rows = parsed_rows[:MAX_UPLOAD_ROWS_PER_BATCH]
    now_ts = int(datetime.now(UTC).timestamp())
    candidate_ids = [
        (r.get("complaint_id") or f"UPL-{now_ts}-{idx}")[:64]
        for idx, r in enumerate(candidate_rows)
    ]
    existing_ids = (
        {
            row[0]
            for row in db.query(Complaint.complaint_id)
            .filter(Complaint.complaint_id.in_(candidate_ids))
            .all()
        }
        if candidate_ids
        else set()
    )

    inserted = 0
    redactions = 0
    for row, cid in zip(candidate_rows, candidate_ids, strict=True):
        if cid in existing_ids:
            continue
        existing_ids.add(cid)
        txt = row.get("text") or row.get("description") or ""
        if len(txt) < 3:
            continue
        red = redact_pii(txt)
        redactions += red.total_redactions
        db.add(
            Complaint(
                complaint_id=cid,
                created_at=datetime.now(UTC),
                district=row.get("district", "Synthetic District North")[:128],
                ward=row.get("ward", "SYN-W01")[:64],
                department=row.get("department", "Public Health Engineering")[:128],
                service_category=row.get(
                    "service_category", row.get("category", "water")
                )[:64],
                text=red.redacted_text,
                language=row.get("language", "en")[:16],
                complainant_hash=_compute_complainant_hash(
                    row.get("complainant_hash") or cid
                ),
                status=row.get("status", "OPEN")[:32],
                closure_type=row.get("closure_type", "PENDING")[:32],
                closure_remark=redact_pii(row.get("closure_remark", "")).redacted_text,
                is_synthetic=True,
            )
        )
        inserted += 1

    db.add(
        DatasetUpload(
            filename=filename,
            uploaded_by=actor_username,
            total_rows=len(parsed_rows),
            processed_rows=inserted,
            failed_rows=max(0, len(parsed_rows) - inserted),
            pii_redactions=redactions,
            status="Completed",
        )
    )
    db.add(
        AuditLogModel(
            actor_username=actor_username,
            action="COMPLAINTS_UPLOADED",
            module="Complaints",
            entity_id=filename,
            changes_summary=f"Uploaded {inserted} records; PII redactions={redactions}.",
        )
    )
    db.commit()
    return UploadSummary(
        inserted=inserted, pii_redactions=redactions, filename=filename
    )
