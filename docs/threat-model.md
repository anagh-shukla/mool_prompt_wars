# Threat Model (STRIDE) — MOOL (मूल)

| Threat Category | Attack / Failure Vector | Mitigation Implemented | Verification |
|---|---|---|---|
| **Spoofing** | Forged session cookie or stolen credentials | Argon2id password hashing; HMAC-SHA256 signed `httpOnly`, `SameSite=Lax` cookie; rate-limited `/v1/auth/login` (10/min) | `test_security_headers_and_unauthenticated_block` |
| **Tampering** | CSRF on feedback/intervention POSTs; audit log alteration | Double-submit `X-CSRF-Token` verified via `secrets.compare_digest`; append-only SHA-256 hash-chained `audit_log` | `test_csrf_feedback_intervention_and_audit_chain` |
| **Repudiation** | Officer or pipeline denies a model output or decision | Every batch, feedback, and intervention writes `(model_version, input_hash, actor_id, entry_hash)` to `audit_log` | `verify_audit_chain` test |
| **Information Disclosure** | Cross-department data leak; small-cell re-identification (`k<5`); PII in text/logs | Postgres RLS (`NOBYPASSRLS` + `SET LOCAL app.current_department`); `filter_k_anonymous(k=5)`; Presidio + Indian/Devanagari PII redactor + `sanitize_log_text` | `test_department_isolation_and_small_cell_suppression`, Hypothesis PII & `k<5` property tests |
| **Denial of Service** | Heavy queries or brute-force writes | `slowapi` rate limits on login/write routes; bounded Pydantic `Query`/`Field` limits; pagination everywhere | Schema bounds + `slowapi` middleware |
| **Elevation of Privilege** | Officer or viewer accessing Admin `/v1/audit` or `/v1/ingest` | Explicit RBAC dependencies (`require_admin`, `require_writer`) + non-root Docker containers (`cap_drop: ALL`, `read_only: true`) | `test_department_isolation_and_small_cell_suppression`, `test_viewer_readonly_and_openapi_contract` |
