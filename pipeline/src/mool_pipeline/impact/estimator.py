"""Interrupted time series + difference-in-differences impact estimator."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import statsmodels.api as sm


@dataclass(frozen=True)
class ImpactResult:
    """Measured intervention impact with uncertainty and inconclusive guard."""

    impact_pct: float | None
    ci_low: float | None
    ci_high: float | None
    p_value: float | None
    is_inconclusive: bool
    verdict_en: str
    verdict_hi: str


def estimate_diff_in_diff(
    pre_treated: list[int],
    post_treated: list[int],
    pre_control: list[int],
    post_control: list[int],
    min_pre_weeks: int = 4,
    min_post_weeks: int = 3,
    min_total_complaints: int = 20,
) -> ImpactResult:
    """Estimate relative change via DiD OLS with comparison district and uncertainty."""
    total_complaints = sum(pre_treated) + sum(post_treated)
    if (
        len(pre_treated) < min_pre_weeks
        or len(post_treated) < min_post_weeks
        or len(pre_control) < min_pre_weeks
        or len(post_control) < min_post_weeks
        or total_complaints < min_total_complaints
    ):
        return ImpactResult(
            impact_pct=None,
            ci_low=None,
            ci_high=None,
            p_value=None,
            is_inconclusive=True,
            verdict_en="Inconclusive: insufficient pre/post weeks or complaint volume.",
            verdict_hi="अनिश्चित: पर्याप्त सप्ताह या शिकायत संख्या अभी उपलब्ध नहीं है।",
        )

    y = np.array(pre_treated + post_treated + pre_control + post_control, dtype=float)
    treat = np.array(
        [1.0] * (len(pre_treated) + len(post_treated))
        + [0.0] * (len(pre_control) + len(post_control))
    )
    post = np.array(
        [0.0] * len(pre_treated)
        + [1.0] * len(post_treated)
        + [0.0] * len(pre_control)
        + [1.0] * len(post_control)
    )
    interaction = treat * post
    x = sm.add_constant(np.column_stack([treat, post, interaction]))
    model = sm.OLS(y, x).fit()

    coef = float(model.params[3])
    ci = model.conf_int(alpha=0.05)[3]
    p_val = float(model.pvalues[3])

    pre_mean = max(float(np.mean(pre_treated)), 1.0)
    impact_pct = round((coef / pre_mean) * 100.0, 1)
    ci_low = round((float(ci[0]) / pre_mean) * 100.0, 1)
    ci_high = round((float(ci[1]) / pre_mean) * 100.0, 1)

    crosses_zero = ci_low <= 0.0 <= ci_high
    is_inconclusive = crosses_zero or p_val > 0.05
    direction = "fell" if impact_pct < 0 else "rose"
    direction_hi = "कम हुईं" if impact_pct < 0 else "बढ़ीं"
    abs_pct = abs(impact_pct)

    if is_inconclusive:
        verdict_en = (
            f"Complaints {direction} {abs_pct}%, but results are not yet certain "
            f"(95% CI: {ci_low}% to {ci_high}%)."
        )
        verdict_hi = (
            f"शिकायतें {abs_pct}% {direction_hi}, लेकिन परिणाम अभी पूरी तरह निश्चित नहीं हैं।"
        )
    else:
        verdict_en = (
            f"Complaints {direction} {abs_pct}% relative to comparison district "
            f"(95% CI: {ci_low}% to {ci_high}%; association, not proof of causation)."
        )
        verdict_hi = (
            f"तुलनात्मक जिले की अपेक्षा शिकायतें {abs_pct}% {direction_hi} "
            f"(95% CI: {ci_low}% से {ci_high}%)।"
        )

    return ImpactResult(
        impact_pct=impact_pct,
        ci_low=ci_low,
        ci_high=ci_high,
        p_value=round(p_val, 4),
        is_inconclusive=is_inconclusive,
        verdict_en=verdict_en,
        verdict_hi=verdict_hi,
    )
