"""Core privacy, k-anonymity suppression, and hash-chained audit guardrails."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from typing import Any, Protocol, TypeVar


class HasCount(Protocol):
    """Protocol for aggregate objects exposing complaint_count."""

    complaint_count: int


T = TypeVar("T", bound=HasCount)


def suppress_small_cell(count: int, k: int = 5) -> int | None:
    """Suppress aggregate counts below k (default 5) to prevent re-identification."""
    return count if count >= k else None


def filter_k_anonymous[T: HasCount](items: Sequence[T], k: int = 5) -> list[T]:
    """Filter out any aggregate cluster/alert with fewer than k complaints."""
    return [item for item in items if item.complaint_count >= k]


def compute_audit_entry_hash(
    seq_num: int,
    prev_hash: str,
    model_version: str,
    input_hash: str,
    actor_id: str,
    action: str,
    payload_json: dict[str, Any],
) -> str:
    """Compute deterministic SHA-256 hash for an append-only audit log entry."""
    canonical = json.dumps(
        {
            "seq_num": seq_num,
            "prev_hash": prev_hash,
            "model_version": model_version,
            "input_hash": input_hash,
            "actor_id": actor_id,
            "action": action,
            "payload": payload_json,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_audit_chain(entries: Sequence[dict[str, Any]]) -> bool:
    """Verify hash-chain integrity across ordered audit log entries."""
    prev = "0" * 64
    for entry in sorted(entries, key=lambda e: int(e["seq_num"])):
        if entry["prev_hash"] != prev:
            return False
        expected = compute_audit_entry_hash(
            seq_num=int(entry["seq_num"]),
            prev_hash=str(entry["prev_hash"]),
            model_version=str(entry["model_version"]),
            input_hash=str(entry["input_hash"]),
            actor_id=str(entry["actor_id"]),
            action=str(entry["action"]),
            payload_json=dict(entry["payload_json"]),
        )
        if entry["entry_hash"] != expected:
            return False
        prev = str(entry["entry_hash"])
    return True


_LOG_PII_PATTERNS = (
    re.compile(r"(?<!\d)(?:\+91[\s\-]?|0)?[6-9]\d{9}(?!\d)"),
    re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
    re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b"),
    re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}\b"),
)


def sanitize_log_text(message: str) -> str:
    """Scrub accidental PII patterns before writing any application log."""
    cleaned = message
    for pat in _LOG_PII_PATTERNS:
        cleaned = pat.sub("<REDACTED>", cleaned)
    return cleaned
