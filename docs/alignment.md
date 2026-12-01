# Problem Statement Alignment & Traceability Matrix — MOOL (मूल)

**North Star**: Fewer repeat complaints (not merely faster classification).

| Requirement / Scope / Success Measure | Implementing Module(s) | Test(s) | UI Screen |
|---|---|---|---|
| Hindi/English/Hinglish NLP & language ID | `pipeline/src/mool_pipeline/layer2/embeddings.py` | `test_language_id_and_near_duplicates` | Issues (`hi`/`en` toggle) |
| Taxonomy mapping & macro-F1 | `config/taxonomy.yaml`, `pipeline/src/mool_pipeline/eval/harness.py` | `test_eval_harness_end_to_end` | Issues |
| Structured repeat detection (core) & resolution signals | `pipeline/src/mool_pipeline/layer1/repeats.py`, `config/asset_patterns.yaml` | `test_asset_extraction_and_planted_signals`, `test_property_repeat_detection_is_order_independent` | Issues (Repeat %, What we found) |
| Duplicate / near-duplicate detection & clustering | `pipeline/src/mool_pipeline/layer2/clustering.py` | `test_clustering_hypotheses_alerts_and_golden_narration` | Issues |
| Root-cause hypotheses + counter-evidence + playbooks | `pipeline/src/mool_pipeline/layer3/engine.py`, `config/playbooks.yaml` | `test_clustering_hypotheses_alerts_and_golden_narration` | Issue Detail |
| Trend alerts & time-to-detection | `pipeline/src/mool_pipeline/alerts/detector.py` | `test_clustering_hypotheses_alerts_and_golden_narration` | Issues KPI (`New alerts`) |
| Explainable Hindi/English summaries with citations | `pipeline/src/mool_pipeline/narration/narrator.py` | Golden tests in `test_layer2_layer3_eval.py` | Issue Detail |
| Officer feedback loop (Accept/Reject/Edit) & `make tune` | `apps/api/src/mool_api/api/routes.py`, `pipeline/src/mool_pipeline/tune/proposer.py` | `test_csrf_feedback_intervention_and_audit_chain`, `test_tune_proposes_diff_without_auto_applying` | Issue Detail |
| Intervention tracking & before/after impact (ITS + DiD) | `pipeline/src/mool_pipeline/impact/estimator.py` | `test_impact_estimator_effect_and_inconclusive` | Interventions |
| Weekly bilingual digest export (`/out/digests`) | `pipeline/src/mool_pipeline/digest/generator.py` | `test_weekly_digest_bilingual_and_k5_suppression` | Offline HTML/PDF |
| PII redaction (incl. Devanagari) & salted tokens | `pipeline/src/mool_pipeline/privacy/redactor.py` | `test_redactor_catches_indian_pii_and_devanagari`, Hypothesis leak tests | Admin (Redaction stats) |
| `k >= 5` suppression, no adverse action, hash-chained audit | `apps/api/src/mool_api/domain/guardrails.py` | `test_property_k_anonymity_suppression`, `test_department_isolation_and_small_cell_suppression` | Admin (Audit log) |
| **Stubbed**: Consented Speech-to-Text (`faster-whisper` / IndicConformer) | `pipeline/src/mool_pipeline/stubs/optional_hooks.py` | `test_consent_gated_stt_stub` | Disabled by default (`MOOL_ENABLE_CONSENTED_STT=false`) |
| **Stubbed**: Optional Local LLM Rephraser (Ollama) | `pipeline/src/mool_pipeline/stubs/optional_hooks.py` | `test_clustering_hypotheses_alerts_and_golden_narration` | Disabled by default (`MOOL_ENABLE_LLM_NARRATION=false`) |
