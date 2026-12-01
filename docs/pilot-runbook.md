# MOOL (मूल) Pilot Rollout Runbook (Weeks 0–12)

## Phase 1: Weeks 0–2 — Data Intake & Privacy Verification
1. Obtain de-identified historical export matching `docs/data-request.md`.
2. Update `config/column_mapping.yaml` and `config/asset_patterns.yaml` for department-specific asset IDs.
3. Run ingest & PII redaction audit; verify zero PII leakage in `data_quality_reports` and sample 100 redacted records manually.
4. Provision department officer accounts scoped via PostgreSQL Row-Level Security (RLS).

## Phase 2: Weeks 3–6 — Historical Backtest & Officer Review (50–100 Clusters)
1. Run `make nightly` on 12–18 months of historical data.
2. Conduct structured review sessions with 2–3 nodal officers per department covering **50–100 surfaced clusters**.
3. Officers record **Accept / Not useful / Edit** with reason codes in the UI.
4. Run `make tune` to review proposed threshold diffs (`config/thresholds.yaml`) and approve/reject manually.
5. Target gate before shadow mode: **>= 70% officer acceptance+edit usefulness**, **>= 0.90 planted/known-issue recall**.

## Phase 3: Weeks 7–12 — Shadow Mode & Weekly Digests
1. Schedule `make nightly` as a nightly batch job on incremental daily exports.
2. Generate bilingual HTML/PDF weekly digests (`out/digests/`) for each department.
3. Track at least 3–5 preventive interventions in the **Interventions** screen and review before/after diff-in-diff verdicts at 21–30 day intervals.
4. Keep automated adverse action disabled permanently; all outputs remain human-reviewed drafts.
