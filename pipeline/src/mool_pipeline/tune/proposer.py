"""Propose human-approved threshold diffs from officer feedback labels (never auto-applied)."""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class FeedbackStats:
    """Summary of officer review decisions."""

    accepted: int
    rejected: int
    edited: int

    @property
    def total(self) -> int:
        return self.accepted + self.rejected + self.edited

    @property
    def acceptance_rate(self) -> float:
        return round(self.accepted / max(self.total, 1), 4)


def propose_threshold_diff(
    thresholds_path: Path,
    stats: FeedbackStats,
) -> str:
    """Compute a unified diff against config/thresholds.yaml for human approval."""
    original_text = thresholds_path.read_text(encoding="utf-8")
    cfg = yaml.safe_load(original_text)

    current_min_score = float(cfg["layer3"]["min_hypothesis_score"])
    if stats.total >= 5 and stats.acceptance_rate < 0.7:
        cfg["layer3"]["min_hypothesis_score"] = round(min(0.65, current_min_score + 0.05), 2)
    elif stats.total >= 5 and stats.acceptance_rate > 0.9:
        cfg["layer3"]["min_hypothesis_score"] = round(max(0.25, current_min_score - 0.02), 2)

    proposed_text = yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True)
    diff = difflib.unified_diff(
        original_text.splitlines(keepends=True),
        proposed_text.splitlines(keepends=True),
        fromfile=f"a/{thresholds_path.name}",
        tofile=f"b/{thresholds_path.name} (proposed)",
    )
    return "".join(diff)
