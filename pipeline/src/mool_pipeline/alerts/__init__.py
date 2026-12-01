"""Statistical trend alerts using Poisson baseline + EWMA/CUSUM."""

from mool_pipeline.alerts.detector import AlertSignal, detect_cluster_alerts

__all__ = ["AlertSignal", "detect_cluster_alerts"]
