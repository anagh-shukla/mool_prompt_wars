"""Tests for Layer 2 clustering, Layer 3 hypotheses, alerts, Hindi/English narration, and eval."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from mool_pipeline.alerts.detector import detect_cluster_alerts
from mool_pipeline.eval.harness import run_evaluation
from mool_pipeline.ingest.loader import CanonicalGrievance
from mool_pipeline.layer1.repeats import detect_repeats, load_asset_rules
from mool_pipeline.layer2.clustering import (
    cluster_department_records,
    detect_near_duplicates,
)
from mool_pipeline.layer2.embeddings import HashingTfidfEmbedder, detect_language
from mool_pipeline.layer3.engine import score_cluster_hypotheses
from mool_pipeline.narration.narrator import render_hypothesis_summary
from mool_pipeline.stubs.optional_hooks import (
    rephrase_with_local_llm,
    transcribe_consented_audio,
)


def _sample_grievance(idx: int, desc: str, days_ago: int = 1) -> CanonicalGrievance:
    now = datetime(2026, 11, 30, tzinfo=UTC)
    created = now - timedelta(days=days_ago)
    return CanonicalGrievance(
        complaint_id=f"SYN-{idx:04d}",
        created_at=created,
        closed_at=created + timedelta(days=2),
        sla_due_at=created + timedelta(days=10),
        department="Public Health Engineering",
        category="Hand Pump Repair",
        subcategory="Asset Failure",
        district="Sehore",
        block="Ashta",
        village="Ashta-Gram-1",
        complainant_token=f"tok-{idx % 3}",
        description_redacted=desc,
        closure_remark_redacted="Resolved",
        status="reopened",
        reopen_count=1,
        channel="181-Call",
        is_generic_closure=True,
        is_synthetic=True,
        content_hash=f"h-{idx}",
    )


def test_language_id_and_near_duplicates() -> None:
    """Verify offline language detection and near-duplicate detection."""
    assert detect_language("हैंडपंप खराब है") == "hi"
    assert detect_language("Hand pump broken in Sehore") == "en"

    repo_root = Path(__file__).resolve().parents[2]
    rules = load_asset_rules(repo_root / "config" / "asset_patterns.yaml")
    recs = [
        _sample_grievance(1, "Hand pump HP-1042 near Ashta market is broken again no water"),
        _sample_grievance(2, "Hand pump HP-1042 near Ashta market is broken again no water"),
    ]
    l1 = detect_repeats(recs, rules)
    emb = HashingTfidfEmbedder().encode([r.grievance.description_redacted for r in l1])
    dups = detect_near_duplicates(l1, emb)
    assert len(dups) == 1
    assert dups[0][2] >= 0.9


def test_clustering_hypotheses_alerts_and_golden_narration() -> None:
    """Verify clustering, Layer 3 scoring, alerts, and bilingual golden narration."""
    repo_root = Path(__file__).resolve().parents[2]
    rules = load_asset_rules(repo_root / "config" / "asset_patterns.yaml")
    recs = [
        _sample_grievance(
            i,
            "Hand pump HP-1042 near Ashta market is broken again no water",
            days_ago=1 if i < 10 else 20 + (i % 4) * 7,
        )
        for i in range(24)
    ]
    l1 = detect_repeats(recs, rules)
    embs = HashingTfidfEmbedder().encode([r.grievance.description_redacted for r in l1])
    clusters = cluster_department_records("Public Health Engineering", l1, embs, min_cluster_size=8)
    assert len(clusters) >= 1
    clu = clusters[0]
    assert clu.complaint_count >= 5

    hyps = score_cluster_hypotheses(
        clu,
        l1,
        repo_root / "config" / "taxonomy.yaml",
        repo_root / "config" / "playbooks.yaml",
        reference_now=datetime(2026, 12, 1, tzinfo=UTC),
    )
    assert len(hyps) >= 1
    top = hyps[0]
    assert top.status == "draft"
    assert len(top.counter_evidence) >= 1
    assert len(top.confirm_data) >= 1

    en_sum, hi_sum = render_hypothesis_summary(clu, top)
    assert top.cited_complaint_ids[0] in en_sum
    assert top.cited_complaint_ids[0] in hi_sum
    assert "शिकायतें" in hi_sum
    assert rephrase_with_local_llm(en_sum, top.cited_complaint_ids) == en_sum

    alerts = detect_cluster_alerts(clu, l1, min_weekly_count=5)
    assert len(alerts) >= 1


def test_consent_gated_stt_stub() -> None:
    """Verify STT stub blocks without consent and stays disabled by default."""
    try:
        transcribe_consented_audio("audio.wav", citizen_consent_granted=False)
        raise AssertionError("Expected PermissionError")
    except PermissionError:
        pass


def test_eval_harness_end_to_end(tmp_path: Path) -> None:
    """Verify eval harness computes metrics and writes report."""
    repo_root = Path(__file__).resolve().parents[2]
    report = tmp_path / "eval-report.md"
    metrics = run_evaluation(
        repo_root=repo_root,
        work_dir=tmp_path / "data",
        out_report=report,
        rows=1500,
        use_hashing_embedder=True,
    )
    assert report.exists()
    assert metrics.pii_redaction_recall >= 0.9
    assert metrics.taxonomy_macro_f1 >= 0.8
    assert metrics.planted_pattern_recall >= 0.6
