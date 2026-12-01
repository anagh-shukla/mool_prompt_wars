# MOOL (मूल) Performance & Efficiency Report

> Measured on local CPU-only laptop (`rows=100000`).

| Stage | Measured | Budget |
|---|---|---|
| PII Redaction (Presidio + Indian) | 243.97 s | - |
| Layer 1 Repeat Detection (100000 rows) | 5.98 s | - |
| Batched Embedding (1024-d) | 4.96 s | - |
| **Total Nightly Batch** | **254.91 s** (4.25 min) | < 30 min |
| API `/v1/issues` p95 Latency | 23.8 ms | < 300 ms |
