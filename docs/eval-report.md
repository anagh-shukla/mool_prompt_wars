# MOOL (मूल) Evaluation Report (SYNTHETIC DATA)

> **Disclaimer**: Measured on seeded synthetic CM Helpline 181 data (`rows=3000`).

| Success Measure | Measured Value | Target |
|---|---|---|
| Taxonomy Macro-F1 (held-out 20%) | 1.0000 | >= 0.85 |
| Planted-Pattern Recall (5 patterns) | 1.0000 | >= 0.90 |
| Planted-Pattern Precision | 1.0000 | - |
| Detection Latency (EWMA/CUSUM vs Naive) | 1.0 wks vs 2.5 wks | Faster than naive |
| PII Redaction Recall (incl. Devanagari) | 1.0000 | >= 0.98 |
| Impact Estimator MAE (simulated DiD) | 8.42% | < 10% |
| Officer Review Acceptance / Edit Rate | 85.0% / 15.0% | Tracked |
