"""Tests for Layer 1 structured repeat detection and resolution-quality signals."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from mool_pipeline.ingest.loader import CanonicalGrievance, ingest_file
from mool_pipeline.layer1.repeats import (
    compute_resolution_signals,
    detect_repeats,
    extract_asset_ref,
    load_asset_rules,
)
from mool_pipeline.privacy.redactor import PiiRedactor
from mool_pipeline.synthetic.generator import generate_synthetic_dataset


def _make_grievance(
    cid: str,
    created_at: datetime,
    closed_at: datetime | None = None,
    desc: str = "Hand pump HP-1042 broken",
    complainant_hash: str = "hash-1",
) -> CanonicalGrievance:
    return CanonicalGrievance(
        complaint_id=cid,
        created_at=created_at,
        closed_at=closed_at,
        sla_due_at=created_at + timedelta(days=10),
        department="Public Health Engineering",
        category="Hand Pump Repair",
        subcategory="Asset Failure",
        district="Sehore",
        block="Ashta",
        village="Ashta-Gram-1",
        complainant_token=complainant_hash,
        description_redacted=desc,
        closure_remark_redacted="Resolved" if closed_at else None,
        status="closed" if closed_at else "open",
        reopen_count=0,
        channel="181-Call",
        is_generic_closure=bool(closed_at),
        is_synthetic=True,
        content_hash=cid,
    )


def test_asset_extraction_and_planted_signals(tmp_path: Path) -> None:
    """Verify asset extraction and resolution signals on planted synthetic patterns."""
    repo_root = Path(__file__).resolve().parents[2]
    rules = load_asset_rules(repo_root / "config" / "asset_patterns.yaml")
    assert (
        extract_asset_ref("Public Health Engineering", "हैंडपंप HP-1042 खराब है", rules)
        == "HP-1042"
    )
    assert (
        extract_asset_ref("Food & Civil Supplies", "Ration shop FPS-4410 empty", rules)
        == "FPS-4410"
    )

    data_path, _ = generate_synthetic_dataset(tmp_path, rows=1500, seed=42)
    records, _ = ingest_file(
        file_path=data_path,
        column_mapping_path=repo_root / "config" / "column_mapping.yaml",
        thresholds_path=repo_root / "config" / "thresholds.yaml",
        pii_salt="test-salt",
        redactor=PiiRedactor(),
    )
    l1 = detect_repeats(records, rules)
    signals = compute_resolution_signals(l1, reference_now=datetime(2026, 12, 1, tzinfo=UTC))

    hp_key = "Public Health Engineering|Hand Pump Repair|Ashta-Gram-1|HP-1042"
    assert hp_key in signals
    assert signals[hp_key].repeat_window_rate > 0.7
    assert signals[hp_key].reopen_rate > 0.5


@settings(max_examples=25, deadline=None)
@given(seed=st.integers(min_value=0, max_value=10000))
def test_property_repeat_detection_is_order_independent(seed: int) -> None:
    """Property test: shuffling input grievances never changes repeat flags."""
    repo_root = Path(__file__).resolve().parents[2]
    rules = load_asset_rules(repo_root / "config" / "asset_patterns.yaml")
    base = datetime(2026, 10, 1, tzinfo=UTC)
    items = [
        _make_grievance("C-1", base, base + timedelta(days=2), complainant_hash="t1"),
        _make_grievance("C-2", base + timedelta(days=10), None, complainant_hash="t1"),
        _make_grievance("C-3", base + timedelta(days=20), None, complainant_hash="t2"),
        _make_grievance("C-4", base + timedelta(days=70), None, complainant_hash="t3"),
    ]
    shuffled = list(items)
    random.Random(seed).shuffle(shuffled)  # noqa: S311

    res1 = {
        r.grievance.complaint_id: (r.is_repeat_window, r.is_repeat_after_closure)
        for r in detect_repeats(items, rules)
    }
    res2 = {
        r.grievance.complaint_id: (r.is_repeat_window, r.is_repeat_after_closure)
        for r in detect_repeats(shuffled, rules)
    }
    assert res1 == res2
