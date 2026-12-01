# Data Request Specification — CM Helpline 181 Department Pilot

To transition MOOL (मूल) from synthetic pilot data to an initial historical backtest, request a **de-identified** CSV or Parquet export covering 12–18 months with the following fields (configured in `config/column_mapping.yaml`):

| Canonical Field | Required | Description & Purpose |
|---|---|---|
| `complaint_id` | Yes | Unique ticket identifier (for citations and audit linkage) |
| `created_at` | Yes | Grievance registration timestamp (ISO-8601) |
| `closed_at` | Recommended | Closure timestamp (for 30-day repeat-after-closure & SLA breach) |
| `sla_due_at` | Recommended | Departmental SLA deadline (for process bottleneck detection) |
| `department` | Yes | Assigned department name |
| `category` / `subcategory` | Recommended | Helpline intake category and subcategory |
| `district` / `block` / `village` | Yes (District) | LGD geographic hierarchy (aggregates < 5 suppressed) |
| `complainant_phone_or_id` | Recommended | Pre-hashed or raw phone/ID **only for salted HMAC-SHA256 tokenization at ingest**; never stored |
| `description_text` | Yes | Citizen grievance text (PII-redacted before embedding or storage; asset/scheme IDs preserved) |
| `closure_remark` | Recommended | Officer closure remark (for generic-remark & semantic-mismatch signals) |
| `status` | Yes | Current status (`open`, `closed`, `reopened`) |
| `reopen_count` | Recommended | Number of times citizen/helpline reopened the ticket |
| `channel` | Optional | Intake channel (`181-Call`, `Web-Portal`, etc.) |
| `baseline_volumes` | Recommended | Monthly total grievance volume per department/district for denominator checks |

## Privacy & DPDP Act 2023 Minimization
- Raw names, phone numbers, Aadhaar, PAN, Voter ID, UPI IDs, and addresses are redacted in-memory before any persistence or embedding.
- No audio recordings are ingested without explicit citizen consent (`MOOL_ENABLE_CONSENTED_STT=false` by default).
