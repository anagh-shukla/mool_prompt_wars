"""Transparent rule+score root-cause hypothesis engine and YAML playbook mapping."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from mool_pipeline.ingest.loader import load_yaml_config
from mool_pipeline.layer1.repeats import Layer1Record
from mool_pipeline.layer2.clustering import ClusterResult

_SUPPLY_KW = ("stock", "ration", "wheat", "rice", "anaj", "स्टॉक", "राशन", "गेहूं", "चावल", "कमी")
_DELAY_KW = ("delay", "pending", "months", "verification", "लंबित", "देरी", "सत्यापन", "माह")
_ELIGIBILITY_KW = ("eligible", "eligibility", "document", "rejected", "पात्रता", "दस्तावेज", "अपात्र")
_PORTAL_KW = ("portal", "server", "502", "error", "otp", "ekyc", "पोर्टल", "सर्वर", "ओटीपी", "एरर")
_ROUTING_KW = ("wrong department", "transfer", "jurisdiction", "गलत विभाग", "अन्य विभाग")


@dataclass(frozen=True)
class HypothesisCandidate:
    """Draft root-cause hypothesis with supporting evidence, counter-evidence, and playbook."""

    id: str
    cluster_id: str
    department: str
    root_cause_key: str
    label_en: str
    label_hi: str
    score: float
    evidence: list[dict[str, Any]]
    counter_evidence: list[str]
    confirm_data: list[str]
    cited_complaint_ids: list[str]
    recommended_action_en: str
    recommended_action_hi: str
    owner_role: str
    expected_indicator: str
    review_days: int
    status: str = "draft"


def _kw_ratio(texts: list[str], keywords: tuple[str, ...]) -> float:
    if not texts:
        return 0.0
    hits = sum(1 for t in texts if any(kw in t.lower() for kw in keywords))
    return hits / len(texts)


def _compute_cluster_features(
    cluster: ClusterResult,
    members: list[Layer1Record],
    reference_now: datetime,
) -> dict[str, float]:
    n = max(len(members), 1)
    texts = [m.grievance.description_redacted for m in members]
    remarks = [m.grievance.closure_remark_redacted or "" for m in members]

    asset_counts = Counter(m.asset_ref for m in members if m.asset_ref is not None)
    top_asset_share = (asset_counts.most_common(1)[0][1] / n) if asset_counts else 0.0

    dist_counts = Counter(m.grievance.district for m in members)
    top_dist_share = dist_counts.most_common(1)[0][1] / n
    distinct_districts = len(dist_counts)

    reopen_rate = (
        sum(
            1
            for m in members
            if m.grievance.reopen_count > 0 or m.grievance.status == "reopened"
        )
        / n
    )
    repeat_win_rate = sum(1 for m in members if m.is_repeat_window) / n
    repeat_cls_rate = sum(1 for m in members if m.is_repeat_after_closure) / n

    sla_breaches = 0
    sla_total = 0
    for m in members:
        due = m.grievance.sla_due_at
        if due is None:
            continue
        sla_total += 1
        check = m.grievance.closed_at or reference_now
        if check > due:
            sla_breaches += 1
    sla_breach_rate = (sla_breaches / sla_total) if sla_total > 0 else 0.0

    closed_members = [m for m in members if m.grievance.closure_remark_redacted]
    generic_closure_rate = (
        sum(1 for m in closed_members if m.grievance.is_generic_closure) / len(closed_members)
        if closed_members
        else 0.0
    )
    mismatches = [
        m.closure_mismatch_score for m in members if m.closure_mismatch_score is not None
    ]
    mean_mismatch = (sum(mismatches) / len(mismatches)) if mismatches else 0.0

    return {
        "same_asset_repeat_rate": min(1.0, top_asset_share * (0.5 + 0.5 * repeat_win_rate)),
        "reopen_rate": reopen_rate,
        "geographic_concentration": top_dist_share,
        "supply_keyword_ratio": _kw_ratio(texts, _SUPPLY_KW),
        "district_unit_concentration": top_dist_share,
        "repeat_within_window_rate": repeat_win_rate,
        "sla_breach_rate": sla_breach_rate,
        "delay_keyword_ratio": _kw_ratio(texts, _DELAY_KW),
        "single_dept_concentration": 1.0,
        "repeat_after_closure_rate": repeat_cls_rate,
        "generic_closure_rate": generic_closure_rate,
        "closure_semantic_mismatch": mean_mismatch,
        "eligibility_keyword_ratio": _kw_ratio(texts, _ELIGIBILITY_KW),
        "rejection_closure_rate": _kw_ratio(remarks, ("rejected", "ineligible", "अपात्र")),
        "multi_district_spread": min(1.0, max(0, distinct_districts - 1) / 4.0),
        "portal_keyword_ratio": _kw_ratio(texts, _PORTAL_KW),
        "spike_z_score": min(1.0, len(members) / 100.0),
        "routing_keyword_ratio": _kw_ratio(texts, _ROUTING_KW),
        "transfer_remark_rate": _kw_ratio(remarks, ("transfer", "forwarded", "अंतरित")),
    }


def _build_counter_evidence(
    cause_key: str,
    features: dict[str, float],
    distinct_districts: int,
) -> list[str]:
    counters: list[str] = []
    if cause_key == "asset_infrastructure_failure" and features["same_asset_repeat_rate"] < 0.25:
        counters.append("Fewer than 25% of complaints reference a single recurring asset ID.")
    if cause_key == "systemic_portal_issue" and distinct_districts < 2:
        counters.append(
            f"Complaints are concentrated in {distinct_districts} district, "
            "arguing against a state-wide portal outage."
        )
    if cause_key == "closure_without_resolution" and features["generic_closure_rate"] < 0.2:
        counters.append("Most closed cases include specific rather than generic closure remarks.")
    if cause_key == "process_sla_delay" and features["sla_breach_rate"] < 0.25:
        counters.append("Under 25% of complaints in this cluster breached their SLA due date.")
    if cause_key == "supply_stock_gap" and features["supply_keyword_ratio"] < 0.2:
        counters.append("Supply or stock-out keywords appear in under 20% of descriptions.")
    if not counters:
        counters.append(
            "Field verification is still needed to rule out local seasonal demand spikes."
        )
    return counters


def score_cluster_hypotheses(
    cluster: ClusterResult,
    members: list[Layer1Record],
    taxonomy_path: Path,
    playbooks_path: Path,
    reference_now: datetime,
    min_score: float = 0.25,
) -> list[HypothesisCandidate]:
    """Score all root-cause rules for a cluster and return ranked draft hypotheses."""
    tax_cfg = load_yaml_config(taxonomy_path)["root_causes"]
    play_cfg = load_yaml_config(playbooks_path)["playbooks"]

    features = _compute_cluster_features(cluster, members, reference_now)
    distinct_districts = len({m.grievance.district for m in members})
    cited_ids = [m.grievance.complaint_id for m in members[:5]]

    candidates: list[HypothesisCandidate] = []
    for cause_key, spec in tax_cfg.items():
        weights: dict[str, float] = spec["weights"]
        raw_score = sum(float(w) * features.get(feat, 0.0) for feat, w in weights.items())
        score = round(min(1.0, max(0.0, raw_score)), 4)
        if score < min_score:
            continue

        evidence = [
            {
                "signal": feat,
                "value": round(features.get(feat, 0.0), 3),
                "weight": float(w),
            }
            for feat, w in weights.items()
        ]
        playbook = play_cfg[cause_key]
        candidates.append(
            HypothesisCandidate(
                id=f"HYP-{cluster.cluster_id}-{cause_key[:6].upper()}",
                cluster_id=cluster.cluster_id,
                department=cluster.department,
                root_cause_key=cause_key,
                label_en=str(spec["label_en"]),
                label_hi=str(spec["label_hi"]),
                score=score,
                evidence=evidence,
                counter_evidence=_build_counter_evidence(cause_key, features, distinct_districts),
                confirm_data=[str(x) for x in spec["confirm_data"]],
                cited_complaint_ids=cited_ids,
                recommended_action_en=str(playbook["action_en"]),
                recommended_action_hi=str(playbook["action_hi"]),
                owner_role=str(playbook["owner_role"]),
                expected_indicator=str(playbook["expected_indicator"]),
                review_days=int(playbook["review_days"]),
            )
        )

    candidates.sort(key=lambda h: h.score, reverse=True)
    return candidates
