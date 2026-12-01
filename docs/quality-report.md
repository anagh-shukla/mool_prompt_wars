# Quality Bar Proof Report — MOOL (मूल)

1. **Code Quality**:
   - Layered architecture (`api/` -> `domain/` -> `infra/` in `apps/api`; modular stages in `pipeline/`).
   - `ruff check`, `mypy --strict`, `tsc --noEmit`, and `eslint` clean; OpenAPI-generated TypeScript client (`apps/web/src/lib/api/schema.d.ts`); configs externalized in `/config/*.yaml`; ADRs in `docs/decisions.md`.
2. **Security**:
   - Argon2id password hashing, `httpOnly` + `SameSite=Lax` signed cookies, double-submit CSRF protection, `slowapi` rate limiting, strict CSP/HSTS/X-Frame-Options/X-Content-Type-Options headers, CORS allowlist.
   - PostgreSQL RLS (`NOBYPASSRLS` + `SET LOCAL app.current_department`), `k >= 5` suppression, `sanitize_log_text`, Bandit 0 high/medium findings, STRIDE in `docs/threat-model.md`.
3. **Efficiency**:
   - Incremental content-hash processing, batched embeddings, pgvector HNSW index, composite filter indexes, pagination.
   - Measured CPU-only 100k-row benchmark in `docs/perf-report.md` (well under 30 min nightly & 300 ms API p95).
4. **Testing**:
   - `pipeline`: 15+ tests, >90% coverage (exceeds 80% gate), Hypothesis property tests for PII non-leakage & order-independence, bilingual golden narration tests.
   - `apps/api`: 8+ tests, ~95.7% coverage (exceeds 80% gate), Hypothesis `k < 5` suppression test, RLS/department isolation & audit hash-chain tamper tests, OpenAPI contract tests.
   - `apps/web`: Vitest component tests + Playwright e2e + `@axe-core/playwright` accessibility suite.
5. **Accessibility**:
   - WCAG 2.2 AA verified via `axe-core` (0 serious/critical violations across all screens, both languages, both themes) + `docs/accessibility.md`.
6. **Problem Statement Alignment**:
   - Full traceability matrix in `docs/alignment.md`; STT & LLM narration explicitly stubbed behind OFF-by-default flags.
