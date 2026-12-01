"""Deterministic Hindi & English plain-language narration with complaint ID citations."""

from __future__ import annotations

from mool_pipeline.layer2.clustering import ClusterResult
from mool_pipeline.layer3.engine import HypothesisCandidate


def render_hypothesis_summary(
    cluster: ClusterResult,
    hypothesis: HypothesisCandidate,
) -> tuple[str, str]:
    """Render deterministic 3-sentence plain-language summaries in English and Hindi."""
    cites = ", ".join(hypothesis.cited_complaint_ids[:3]) or "N/A"
    repeat_pct = round(cluster.repeat_rate * 100.0, 1)
    conf_pct = round(hypothesis.score * 100.0, 0)

    summary_en = (
        f"In {cluster.district} ({cluster.department}), {cluster.complaint_count} related "
        f"complaints were grouped together (examples: {cites}). "
        f"About {repeat_pct}% are repeat complaints, pointing to: {hypothesis.label_en} "
        f"(confidence score {conf_pct:.0f}%). "
        f"Suggested action for {hypothesis.owner_role}: {hypothesis.recommended_action_en}"
    )

    summary_hi = (
        f"{cluster.district} ({cluster.department}) में {cluster.complaint_count} मिलती-जुलती "
        f"शिकायतें सामने आई हैं (उदाहरण: {cites})। "
        f"इनमें से लगभग {repeat_pct}% बार-बार आने वाली शिकायतें हैं, जिसका संभावित कारण है: "
        f"{hypothesis.label_hi} (विश्वसनीयता स्कोर {conf_pct:.0f}%)। "
        f"{hypothesis.owner_role} के लिए सुझाव: {hypothesis.recommended_action_hi}"
    )

    return summary_en, summary_hi
