"""CSV/Parquet ingestion, column mapping, redaction, and data quality reporting."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from mool_pipeline.privacy.redactor import PiiRedactor, normalize_text, tokenize_complainant


def load_yaml_config(path: Path) -> dict[str, Any]:
    """Load a YAML configuration file safely."""
    with path.open("r", encoding="utf-8") as fh:
        loaded = yaml.safe_load(fh)
    if not isinstance(loaded, dict):
        raise ValueError(f"Expected mapping in {path}")
    return loaded


@dataclass(frozen=True)
class CanonicalGrievance:
    """Redacted, normalized grievance record ready for Layer 1-3 processing."""

    complaint_id: str
    created_at: datetime
    closed_at: datetime | None
    sla_due_at: datetime | None
    department: str
    category: str
    subcategory: str | None
    district: str
    block: str | None
    village: str | None
    complainant_token: str
    description_redacted: str
    closure_remark_redacted: str | None
    status: str
    reopen_count: int
    channel: str | None
    is_generic_closure: bool
    is_synthetic: bool
    content_hash: str


@dataclass(frozen=True)
class DataQualitySummary:
    """Data quality and redaction summary for an ingested batch."""

    total_rows: int
    valid_rows: int
    missing_fields: dict[str, int]
    bad_dates_count: int
    generic_closure_pct: float
    redaction_counts: dict[str, int]


def _parse_dt(value: object) -> datetime | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return None
        dt = value.to_pydatetime()
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=pd.Timestamp.utcnow().tz)
    text = str(value).strip()
    if not text or text.lower() in {"nan", "nat", "none"}:
        return None
    parsed = pd.to_datetime(text, utc=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.to_pydatetime()


def ingest_file(
    file_path: Path,
    column_mapping_path: Path,
    thresholds_path: Path,
    pii_salt: str,
    redactor: PiiRedactor | None = None,
) -> tuple[list[CanonicalGrievance], DataQualitySummary]:
    """Ingest CSV or Parquet, redact PII, and compute a data-quality report."""
    col_cfg = load_yaml_config(column_mapping_path)
    thresh_cfg = load_yaml_config(thresholds_path)

    suffix = file_path.suffix.lower()
    if suffix == ".parquet":
        df = pd.read_parquet(file_path)
    elif suffix == ".csv":
        df = pd.read_csv(file_path)
    else:
        raise ValueError(f"Unsupported file format: {suffix}")

    mapping: dict[str, str] = col_cfg["columns"]
    required: list[str] = col_cfg["required_columns"]
    status_map: dict[str, str] = col_cfg.get("status_mapping", {})
    generic_phrases = {
        p.lower() for p in thresh_cfg.get("layer1", {}).get("generic_closure_phrases", [])
    }

    for req_key in required:
        src_col = mapping[req_key]
        if src_col not in df.columns:
            raise ValueError(f"Missing required column '{src_col}' (mapped from '{req_key}')")

    active_redactor = redactor or PiiRedactor()
    missing_fields: dict[str, int] = {k: 0 for k in mapping}
    bad_dates_count = 0
    generic_closure_count = 0
    closed_total = 0
    redaction_counts: dict[str, int] = {}
    records: list[CanonicalGrievance] = []

    for row in df.to_dict(orient="records"):
        for canon_key, src_col in mapping.items():
            val = row.get(src_col)
            if val is None or (isinstance(val, float) and pd.isna(val)) or str(val).strip() == "":
                missing_fields[canon_key] += 1

        created_at = _parse_dt(row.get(mapping["created_at"]))
        if created_at is None:
            bad_dates_count += 1
            continue

        closed_raw = row.get(mapping["closed_at"])
        closed_at = _parse_dt(closed_raw)
        has_closed_str = (
            closed_raw is not None
            and str(closed_raw).strip() not in {"", "nan", "NaT", "None"}
        )
        if has_closed_str and closed_at is None:
            bad_dates_count += 1

        sla_due_at = _parse_dt(row.get(mapping["sla_due_at"]))

        raw_desc = str(row.get(mapping["description_text"]) or "")
        desc_res = active_redactor.redact(raw_desc)
        for ent, cnt in desc_res.entity_counts.items():
            redaction_counts[ent] = redaction_counts.get(ent, 0) + cnt

        raw_closure = row.get(mapping["closure_remark"])
        closure_redacted: str | None = None
        is_generic = False
        has_closure = raw_closure is not None and not (
            isinstance(raw_closure, float) and pd.isna(raw_closure)
        )
        if has_closure:
            c_res = active_redactor.redact(str(raw_closure))
            for ent, cnt in c_res.entity_counts.items():
                redaction_counts[ent] = redaction_counts.get(ent, 0) + cnt
            closure_redacted = c_res.redacted_text
            if closure_redacted:
                closed_total += 1
                norm_c = normalize_text(closure_redacted).lower().strip(".!।")
                if norm_c in generic_phrases:
                    is_generic = True
                    generic_closure_count += 1

        raw_status = str(row.get(mapping["status"]) or "open").strip().lower()
        status = status_map.get(raw_status, raw_status)
        complaint_id = str(row.get(mapping["complaint_id"])).strip()
        raw_complainant = str(row.get(mapping["complainant_phone_or_id"]) or "")
        complainant_token = tokenize_complainant(raw_complainant, pii_salt)

        reopen_val = row.get(mapping["reopen_count"], 0)
        reopen_count = int(reopen_val) if reopen_val is not None and not pd.isna(reopen_val) else 0

        subcat = row.get(mapping["subcategory"])
        block = row.get(mapping["block"])
        village = row.get(mapping["village"])
        channel = row.get(mapping["channel"])
        is_synthetic = bool(row.get("is_synthetic", True))

        hash_input = f"{complaint_id}|{desc_res.redacted_text}|{status}|{closed_at}|{reopen_count}"
        content_hash = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()

        records.append(
            CanonicalGrievance(
                complaint_id=complaint_id,
                created_at=created_at,
                closed_at=closed_at,
                sla_due_at=sla_due_at,
                department=str(row.get(mapping["department"])).strip(),
                category=str(row.get(mapping["category"]) or "General").strip(),
                subcategory=None if pd.isna(subcat) else str(subcat).strip(),
                district=str(row.get(mapping["district"])).strip(),
                block=None if pd.isna(block) else str(block).strip(),
                village=None if pd.isna(village) else str(village).strip(),
                complainant_token=complainant_token,
                description_redacted=desc_res.redacted_text,
                closure_remark_redacted=closure_redacted,
                status=status,
                reopen_count=reopen_count,
                channel=None if pd.isna(channel) else str(channel).strip(),
                is_generic_closure=is_generic,
                is_synthetic=is_synthetic,
                content_hash=content_hash,
            )
        )

    generic_pct = (generic_closure_count / closed_total * 100.0) if closed_total > 0 else 0.0
    summary = DataQualitySummary(
        total_rows=len(df),
        valid_rows=len(records),
        missing_fields=missing_fields,
        bad_dates_count=bad_dates_count,
        generic_closure_pct=round(generic_pct, 2),
        redaction_counts=redaction_counts,
    )
    return records, summary
