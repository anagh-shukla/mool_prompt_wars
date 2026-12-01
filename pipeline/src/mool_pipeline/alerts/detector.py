"""Weekly Poisson baseline + EWMA/CUSUM spike detection with k>=5 guard."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np
from scipy.stats import poisson

from mool_pipeline.layer1.repeats import Layer1Record
from mool_pipeline.layer2.clustering import ClusterResult


@dataclass(frozen=True)
class AlertSignal:
    """Emerging spike alert for a (cluster x unit) pair."""

    id: str
    cluster_id: str
    department: str
    district: str
    unit: str
    baseline_rate: float
    observed_count: int
    p_value: float
    ewma_score: float
    cusum_score: float
    ttd_weeks: float
    naive_ttd_weeks: float


def detect_cluster_alerts(
    cluster: ClusterResult,
    members: list[Layer1Record],
    min_weekly_count: int = 5,
    p_threshold: float = 0.01,
    ewma_lambda: float = 0.3,
    cusum_k: float = 0.5,
    cusum_h: float = 4.0,
) -> list[AlertSignal]:
    """Run Poisson + EWMA/CUSUM over weekly counts per geographic unit."""
    if not members:
        return []

    by_unit_week: dict[str, Counter[str]] = {}
    all_weeks: set[str] = set()
    for m in members:
        unit = m.grievance.block or m.grievance.district
        iso_year, iso_week, _ = m.grievance.created_at.isocalendar()
        wk = f"{iso_year}-W{iso_week:02d}"
        all_weeks.add(wk)
        by_unit_week.setdefault(unit, Counter())[wk] += 1

    sorted_weeks = sorted(all_weeks)
    if len(sorted_weeks) < 2:
        return []

    alerts: list[AlertSignal] = []
    for unit, wk_counts in by_unit_week.items():
        series = [wk_counts.get(w, 0) for w in sorted_weeks]
        latest = series[-1]
        if latest < min_weekly_count:
            continue

        hist = series[:-1]
        baseline = max(float(np.mean(hist)) if hist else 1.0, 0.5)
        std_dev = max(float(np.std(hist)) if len(hist) > 1 else np.sqrt(baseline), 0.5)

        p_val = float(poisson.sf(latest - 1, baseline))

        ewma = baseline
        cusum = 0.0
        ewma_trigger_idx: int | None = None
        naive_trigger_idx: int | None = None
        naive_thresh = baseline + 3.0 * std_dev

        for idx, count in enumerate(series):
            ewma = ewma_lambda * count + (1.0 - ewma_lambda) * ewma
            z = (count - baseline) / std_dev
            cusum = max(0.0, cusum + z - cusum_k)
            if ewma_trigger_idx is None and count >= min_weekly_count and (
                cusum >= cusum_h or poisson.sf(count - 1, baseline) < p_threshold
            ):
                ewma_trigger_idx = idx
            if naive_trigger_idx is None and count >= min_weekly_count and count >= naive_thresh:
                naive_trigger_idx = idx

        if p_val < p_threshold or cusum >= cusum_h:
            first_nonzero = next((i for i, c in enumerate(series) if c > 0), 0)
            ttd = float(max(0, (ewma_trigger_idx or len(series) - 1) - first_nonzero))
            naive_idx = naive_trigger_idx if naive_trigger_idx is not None else len(series)
            naive_ttd = float(max(0, naive_idx - first_nonzero))
            alerts.append(
                AlertSignal(
                    id=f"ALT-{cluster.cluster_id}-{unit[:6].upper()}",
                    cluster_id=cluster.cluster_id,
                    department=cluster.department,
                    district=cluster.district,
                    unit=unit,
                    baseline_rate=round(baseline, 2),
                    observed_count=latest,
                    p_value=round(p_val, 6),
                    ewma_score=round(ewma, 3),
                    cusum_score=round(cusum, 3),
                    ttd_weeks=ttd,
                    naive_ttd_weeks=naive_ttd,
                )
            )

    return alerts
