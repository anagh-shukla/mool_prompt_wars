"""Tests for M6 impact estimation, weekly digest export, and threshold tuning."""

from __future__ import annotations

from pathlib import Path

from mool_pipeline.digest.generator import DigestIssue, render_weekly_digest
from mool_pipeline.impact.estimator import estimate_diff_in_diff
from mool_pipeline.tune.proposer import FeedbackStats, propose_threshold_diff


def test_impact_estimator_effect_and_inconclusive() -> None:
    """Verify DiD detects strong drop and marks thin data inconclusive."""
    thin = estimate_diff_in_diff([5, 6], [2, 3], [5, 5], [5, 5])
    assert thin.is_inconclusive is True
    assert "Inconclusive" in thin.verdict_en

    strong = estimate_diff_in_diff(
        pre_treated=[50, 52, 48, 51, 49, 50],
        post_treated=[25, 24, 26, 25],
        pre_control=[40, 41, 39, 40, 42, 38],
        post_control=[40, 41, 39, 40],
    )
    assert strong.is_inconclusive is False
    assert strong.impact_pct is not None and strong.impact_pct < -30.0
    assert "association" in strong.verdict_en


def test_weekly_digest_bilingual_and_k5_suppression(tmp_path: Path) -> None:
    """Verify weekly digest suppresses k<5 issues and renders Hindi & English HTML."""
    issues = [
        DigestIssue(
            cluster_id="CLU-1",
            title_en="Hand pump HP-1042 repeated failure",
            title_hi="हैंडपंप HP-1042 बार-बार खराब",
            district="Sehore",
            complaint_count=45,
            repeat_pct=78.0,
            hypothesis_en="Asset failure",
            hypothesis_hi="संपत्ति खराबी",
            action_en="Replace cylinder",
            action_hi="पुर्जे बदलें",
            cited_ids=["SYN-001", "SYN-002"],
        ),
        DigestIssue(
            cluster_id="CLU-SMALL",
            title_en="Small cell hidden",
            title_hi="छोटा समूह",
            district="Sehore",
            complaint_count=3,
            repeat_pct=10.0,
            hypothesis_en="None",
            hypothesis_hi="कोई नहीं",
            action_en="None",
            action_hi="कोई नहीं",
            cited_ids=[],
        ),
    ]
    en_html, _ = render_weekly_digest(
        "Public Health Engineering", issues, tmp_path, lang="en", render_pdf=False
    )
    hi_html, _ = render_weekly_digest(
        "Public Health Engineering", issues, tmp_path, lang="hi", render_pdf=False
    )
    assert "SYNTHETIC DATA" in en_html.read_text(encoding="utf-8")
    assert "Small cell hidden" not in en_html.read_text(encoding="utf-8")
    assert "हैंडपंप HP-1042" in hi_html.read_text(encoding="utf-8")


def test_tune_proposes_diff_without_auto_applying() -> None:
    """Verify make tune produces a unified diff when acceptance rate is low."""
    repo_root = Path(__file__).resolve().parents[2]
    thresh_path = repo_root / "config" / "thresholds.yaml"
    original = thresh_path.read_text(encoding="utf-8")

    diff = propose_threshold_diff(thresh_path, FeedbackStats(accepted=3, rejected=7, edited=0))
    assert "min_hypothesis_score" in diff
    assert thresh_path.read_text(encoding="utf-8") == original
