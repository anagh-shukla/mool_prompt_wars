"""Layer 1 structured repeat detection and resolution-quality signal computation."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import paired_cosine_distances

from mool_pipeline.ingest.loader import CanonicalGrievance, load_yaml_config


@dataclass(frozen=True)
class AssetRule:
    """Compiled YAML regex rule for extracting an asset or service reference."""

    name: str
    department: str
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class Layer1Record:
    """Grievance enriched with Layer 1 asset reference and repeat flags."""

    grievance: CanonicalGrievance
    asset_ref: str | None
    repeat_key: str
    is_repeat_window: bool
    is_repeat_after_closure: bool
    closure_mismatch_score: float | None


@dataclass(frozen=True)
class ResolutionSignals:
    """Aggregated resolution-quality metrics for a repeat key or cluster."""

    key: str
    total_count: int
    repeat_window_rate: float
    repeat_after_closure_rate: float
    reopen_rate: float
    sla_breach_rate: float
    generic_closure_rate: float
    mean_closure_mismatch: float


def load_asset_rules(path: Path) -> list[AssetRule]:
    """Load and compile asset/service extraction regexes from YAML."""
    cfg = load_yaml_config(path)
    rules: list[AssetRule] = []
    for name, spec in cfg.get("patterns", {}).items():
        rules.append(
            AssetRule(
                name=name,
                department=str(spec["department"]),
                pattern=re.compile(str(spec["regex"])),
            )
        )
    return rules


def extract_asset_ref(department: str, text: str, rules: list[AssetRule]) -> str | None:
    """Extract normalized asset/service reference matching department rules."""
    for rule in rules:
        if rule.department == department:
            match = rule.pattern.search(text)
            if match:
                return match.group(1).upper().strip()
    return None


def _compute_closure_mismatch(records: list[CanonicalGrievance]) -> dict[str, float]:
    """Compute 1 - TF-IDF cosine similarity between complaint and closure remark."""
    paired = [
        (r.complaint_id, r.description_redacted, r.closure_remark_redacted)
        for r in records
        if r.closure_remark_redacted
    ]
    if not paired:
        return {}

    descriptions = [p[1] for p in paired]
    remarks = [p[2] for p in paired if p[2] is not None]
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)
    all_texts = descriptions + remarks
    matrix = vectorizer.fit_transform(all_texts)
    n = len(paired)
    distances = paired_cosine_distances(matrix[:n], matrix[n:])
    return {paired[i][0]: round(float(distances[i]), 4) for i in range(n)}


def detect_repeats(
    records: list[CanonicalGrievance],
    asset_rules: list[AssetRule],
    repeat_window_days: int = 45,
    repeat_after_closure_days: int = 30,
) -> list[Layer1Record]:
    """Flag structured repeats in an order-independent manner."""
    if not records:
        return []

    mismatch_map = _compute_closure_mismatch(records)
    ordered = sorted(records, key=lambda r: (r.created_at, r.complaint_id))

    last_seen_by_key: dict[str, datetime] = {}
    last_closed_by_key: dict[str, datetime] = {}
    last_seen_by_complainant: dict[tuple[str, str, str], datetime] = {}
    last_closed_by_complainant: dict[tuple[str, str, str], datetime] = {}

    window_delta = timedelta(days=repeat_window_days)
    closure_delta = timedelta(days=repeat_after_closure_days)

    enriched: list[Layer1Record] = []
    for rec in ordered:
        asset_ref = extract_asset_ref(rec.department, rec.description_redacted, asset_rules)
        loc_unit = rec.village or rec.block or rec.district
        repeat_key = f"{rec.department}|{rec.category}|{loc_unit}|{asset_ref or 'none'}"
        comp_key = (rec.complainant_token, rec.department, rec.category)

        is_repeat_win = False
        if (
            asset_ref is not None
            and repeat_key in last_seen_by_key
            and (rec.created_at - last_seen_by_key[repeat_key]) <= window_delta
        ):
            is_repeat_win = True
        if (
            comp_key in last_seen_by_complainant
            and (rec.created_at - last_seen_by_complainant[comp_key]) <= window_delta
        ):
            is_repeat_win = True

        is_repeat_after = False
        if (
            asset_ref is not None
            and repeat_key in last_closed_by_key
            and timedelta(0) < (rec.created_at - last_closed_by_key[repeat_key]) <= closure_delta
        ):
            is_repeat_after = True
        if (
            comp_key in last_closed_by_complainant
            and timedelta(0)
            < (rec.created_at - last_closed_by_complainant[comp_key])
            <= closure_delta
        ):
            is_repeat_after = True

        last_seen_by_key[repeat_key] = rec.created_at
        last_seen_by_complainant[comp_key] = rec.created_at
        if rec.closed_at is not None:
            prev_kc = last_closed_by_key.get(repeat_key)
            if prev_kc is None or rec.closed_at > prev_kc:
                last_closed_by_key[repeat_key] = rec.closed_at
            prev_cc = last_closed_by_complainant.get(comp_key)
            if prev_cc is None or rec.closed_at > prev_cc:
                last_closed_by_complainant[comp_key] = rec.closed_at

        enriched.append(
            Layer1Record(
                grievance=rec,
                asset_ref=asset_ref,
                repeat_key=repeat_key,
                is_repeat_window=is_repeat_win,
                is_repeat_after_closure=is_repeat_after,
                closure_mismatch_score=mismatch_map.get(rec.complaint_id),
            )
        )

    return enriched


def compute_resolution_signals(
    records: list[Layer1Record],
    reference_now: datetime | None = None,
) -> dict[str, ResolutionSignals]:
    """Aggregate resolution-quality signals per repeat_key."""
    grouped: dict[str, list[Layer1Record]] = defaultdict(list)
    for rec in records:
        grouped[rec.repeat_key].append(rec)

    signals: dict[str, ResolutionSignals] = {}
    for key, items in grouped.items():
        n = len(items)
        repeat_win = sum(1 for i in items if i.is_repeat_window) / n
        repeat_cls = sum(1 for i in items if i.is_repeat_after_closure) / n
        reopen = (
            sum(
                1
                for i in items
                if i.grievance.reopen_count > 0 or i.grievance.status == "reopened"
            )
            / n
        )

        sla_breaches = 0
        sla_total = 0
        for i in items:
            due = i.grievance.sla_due_at
            if due is None:
                continue
            sla_total += 1
            check_dt = i.grievance.closed_at or reference_now
            if check_dt is not None and check_dt > due:
                sla_breaches += 1
        sla_rate = (sla_breaches / sla_total) if sla_total > 0 else 0.0

        closed_items = [i for i in items if i.grievance.closure_remark_redacted]
        gen_rate = (
            sum(1 for i in closed_items if i.grievance.is_generic_closure) / len(closed_items)
            if closed_items
            else 0.0
        )

        mismatches = [
            i.closure_mismatch_score for i in items if i.closure_mismatch_score is not None
        ]
        mean_mismatch = (sum(mismatches) / len(mismatches)) if mismatches else 0.0

        signals[key] = ResolutionSignals(
            key=key,
            total_count=n,
            repeat_window_rate=round(repeat_win, 4),
            repeat_after_closure_rate=round(repeat_cls, 4),
            reopen_rate=round(reopen, 4),
            sla_breach_rate=round(sla_rate, 4),
            generic_closure_rate=round(gen_rate, 4),
            mean_closure_mismatch=round(mean_mismatch, 4),
        )
    return signals
