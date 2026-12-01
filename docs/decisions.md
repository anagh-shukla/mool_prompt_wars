# Architecture Decision Records (ADRs) & Pinned Versions

## ADR-001: Single PostgreSQL + pgvector Database
- **Decision**: Use PostgreSQL 17 with `pgvector` (HNSW index) as the sole relational and vector database.
- **Reason**: Eliminates separate vector DB infrastructure, enables transactional consistency between redacted grievances, embeddings, clusters, and audit logs, and supports native Row-Level Security (RLS).

## ADR-002: PostgreSQL Row-Level Security (RLS) for Department Isolation
- **Decision**: Enforce department-level access control in PostgreSQL via `NOBYPASSRLS` application role (`mool_app`) and `SET LOCAL app.current_department` per transaction.
- **Reason**: Defense in depth—even if an API handler omits a filter, the database prevents a department officer from reading another department's data.

## ADR-003: Salted One-Way Complainant Token + Zero Raw PII Persistence
- **Decision**: Compute `HMAC-SHA256(MOOL_PII_SALT, normalized_complainant_id)` during ingest/redaction and discard raw identifiers. Redact text with Microsoft Presidio + custom Indian/Devanagari recognizers before persistence.
- **Reason**: Enables repeat-complaint detection without storing raw PII, aligning with DPDP Act 2023 data minimization principles.

## ADR-004: Deterministic Narration by Default, Optional Local LLM Flag OFF
- **Decision**: Use Jinja2/Python deterministic Hindi and English templates citing complaint IDs and metrics. `MOOL_ENABLE_LLM_NARRATION=false` and `MOOL_ENABLE_CONSENTED_STT=false` by default.
- **Reason**: Prevents hallucinated root causes or fabricated statistics; keeps the core system 100% deterministic, auditable, and runnable on a CPU-only laptop.

## ADR-005: Configurable Multilingual Embedding Model (`BAAI/bge-m3` / `multilingual-e5-small`)
- **Decision**: Default to `BAAI/bge-m3` with `MOOL_EMBEDDING_MODEL` config switch to `intfloat/multilingual-e5-small`.
- **Reason**: Both run offline on CPU via `sentence-transformers` with strong Hindi/English/Hinglish support; `multilingual-e5-small` provides a lighter-weight CPU option for constrained laptops.

## ADR-006: AuthProvider Protocol (Local Argon2id + Cookie/CSRF, Swappable for OIDC)
- **Decision**: Implement local username/password auth (Argon2id, `httpOnly` + `SameSite=Lax` cookies, CSRF double-submit token) behind an `AuthProvider` protocol.
- **Reason**: Works completely offline in pilot demos while allowing clean swap-in of state SSO/OIDC without modifying route handlers or domain logic.

---

## Pinned Versions

Exact resolved versions are locked in:
- `apps/api/uv.lock`
- `pipeline/uv.lock`
- `apps/web/package-lock.json`
