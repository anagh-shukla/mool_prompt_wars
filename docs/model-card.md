# Model & Analytics Card — MOOL (मूल)

## Intended Use
MOOL is an **aggregate decision-support tool** for Madhya Pradesh department officers to identify recurring public-service bottlenecks and track preventive interventions.

## Prohibited Uses (Enforced in Code)
- **No automated adverse action** against any complainant or government officer.
- **No individual officer or citizen scoring/ranking**.
- **No small-cell reporting** (`k < 5` complaints suppressed in API, UI, and digests).

## Components
1. **PII Redactor**: Microsoft Presidio + custom Indian recognizers (Indian phone, Verhoeff-checked Aadhaar, PAN, Voter ID, UPI, email, Hindi/English honorifics, addresses, Devanagari digits `०-९`).
2. **Multilingual Embeddings**: `BAAI/bge-m3` (1024-d) via `sentence-transformers` with config switch to `intfloat/multilingual-e5-small` (padded to 1024-d for unified pgvector HNSW).
3. **Clustering**: Per-department UMAP + HDBSCAN + c-TF-IDF labels + centroid matching for stable cluster IDs.
4. **Root-Cause Engine**: Deterministic YAML-weighted rules (`config/taxonomy.yaml`) over Layer 1/2 signals, outputting supporting evidence, counter-evidence, and confirming data requests.
5. **Narration**: Deterministic Hindi/English templates citing complaint IDs. Optional local LLM rephraser (`MOOL_ENABLE_LLM_NARRATION`) is **OFF by default**.
6. **Impact Estimator**: Interrupted time series + difference-in-differences with comparison district; outputs `"Inconclusive"` on thin data and never claims causation.
