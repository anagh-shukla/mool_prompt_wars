# MOOL (मूल) — CM Helpline 181 Grievance Root-Cause Analytics Pilot

**MOOL (मूल)** is a self-hosted, explainable analytics pilot for Madhya Pradesh's CM Helpline 181. Its goal is **fewer repeat complaints** by detecting recurring grievance patterns, surfacing likely service-delivery root causes with counter-evidence, recommending preventive interventions, and measuring impact.

> **SYNTHETIC DATA NOTICE**: All demo data, clusters, alerts, and digests in this repository are generated from a seeded synthetic dataset (`SYNTHETIC DATA`) and do not represent real CM Helpline 181 statistics.

## Run in 3 Commands

```bash
cp .env.example .env   # Fill in local passwords/secrets
make up                # Start PostgreSQL+pgvector, FastAPI (/v1), and Next.js UI
make seed && make nightly
```

Open `http://localhost:3000` (API docs at `http://localhost:8000/v1/docs`).

## Key Commands

- `make test` — Run backend (`pytest --cov-fail-under=80` + Hypothesis) and frontend (`vitest`) tests
- `make eval` — Run evaluation harness and write `docs/eval-report.md`
- `make bench` — Run 100k-row CPU benchmark and write `docs/perf-report.md`
- `make tune` — Propose a human-approved threshold diff from officer feedback (never auto-applied)
- `make lint` — Run Ruff, mypy strict, ESLint, Prettier, and TypeScript strict checks
- `make security` — Run Bandit and npm audit
