# E-CIA Test Plan (Week 2 Baseline)

This test plan tracks the six test layers from Section 15.1 of the project problem statement and the validation test cases from Section 15.4 as of Week 2 completion.

## Test Layers (Section 15.1)

| Layer | Week 2 Scope & Verification | Primary Artifacts | Status at End of Week 2 |
| --- | --- | --- | --- |
| Unit tests | Snapshot construction, deterministic graph building, missing-endpoint placeholders, downward BOM explosion, quantity rollup, multilevel where-used, cycle detection, impact classification, ID resolution, all 10 static validation rules, effectivity overlap boundaries, and scoped readiness. | `tests/test_models.py`, `tests/test_graph_builder.py`, `tests/test_traversal.py`, `tests/test_impact.py`, `tests/test_validation_rules.py`, `tests/test_readiness.py`, `tests/test_determinism.py` | Active and passing |
| Integration tests | SQLite schema seeding (clean and defect overlay), `MockPLMAdapter` queries and `get_snapshot()`, FastAPI read endpoints, `where-used?levels=all`, and `GET /validation/static-report` on both clean and defect DBs. Document RAG and LangGraph node persistence arrive in Week 3. | `tests/test_seed.py`, `tests/test_seed_integrity.py`, `tests/test_mock_adapter.py`, `tests/test_api.py`, `tests/test_api_week2.py` | Week 2 persistence & API active; RAG/LangGraph deferred to Week 3 |
| Workflow tests | End-to-end ECR intake, clarification routing, human checkpoint pause/resume, approve/reject/rework transitions, and backend authorization enforcement. | Deferred to Weeks 3–4 | Deferred (Week 3 LangGraph, Week 4 auth) |
| Data-quality tests | All 8 static defects (`D-01` to `D-08`) graded against `data/seed/defect_manifest.json` (plus documented errata in `docs/label_errata.md`), zero clean-seed issues, zero false positives outside fixture, and `D-09` deferred to runtime. | `scripts/score_validation.py`, `tests/test_defect_manifest.py`, `docs/evidence/week2/validation_scorecard.md` | Active (`8 / 8` errata-corrected static defects, `D-09` deferred) |
| Evaluation tests | Deterministic impact findings scored against frozen labels for `ECR-024`, `ECR-031`, `ECR-037`, and holdout `ECR-038` with confirmed and conditional scored separately; golden regression files guard against accidental output drift. | `scripts/score_impacts.py`, `tests/test_impact_scoring.py`, `tests/test_determinism.py`, `tests/golden/` | Active for 4 deterministic scenarios; Week 3/4 expands to full workflow |
| Usability tests | Scenario CLI walkthrough (`python -m scripts.run_scenario ECR-024`) in Week 2; full 5-minute Streamlit demonstration and timed study in Week 4. | `scripts/run_scenario.py` | CLI demo active; Streamlit/time study deferred to Week 4 |

## Validation Test Cases (Section 15.4)

| Test ID | Condition | Week 2 Coverage | Evidence |
| --- | --- | --- | --- |
| `TC-01` | Change housing thickness (`ECR-024`) | Covered at deterministic engine level (`analyse_change` + `score_impacts`) | `tests/test_impact.py`, `tests/golden/ECR-024.json` |
| `TC-02` | Change gear material (`ECR-031`) | Covered at deterministic engine level (`analyse_change` + `score_impacts`) | `tests/test_impact.py`, `tests/golden/ECR-031.json` |
| `TC-03` | Change bearing supplier (`ECR-037`) | Covered at deterministic engine level; the policy retains a conditional work-instruction review candidate and does not emit the changed bearing as a proxy for missing interchangeability evidence. | `tests/test_impact.py`, `tests/golden/ECR-037.json` |
| `TC-04` | Unknown part ID | Engine rejects unknown revision ID (`UnknownRecord`, no fuzzy match); natural-language intake/clarification deferred to Week 3 | `tests/test_impact.py`, `tests/test_api.py`, `tests/test_api_week2.py` |
| `TC-05` | Missing change rationale | Deferred to Week 3 intake clarification workflow | — |
| `TC-06` | BOM cycle blocks ECO readiness | Covered in scoped readiness (`SA-FIX-A-900.A` blocked by `BOM-CYCLE`) and API `409 BOM_CYCLE` | `tests/test_readiness.py`, `tests/test_api.py`, `tests/test_api_week2.py` |
| `TC-07` | Obsolete / stale drawing reference | Covered by `REV-DOC-MISMATCH` on `D-03` (`FIX-PLATE-001.A` / `DRW-FIX-001.B` / `REL-900`) and static report endpoint | `tests/test_validation_rules.py`, `tests/test_defect_manifest.py`, `tests/test_api_week2.py` |
| `TC-08` | Unauthorized approver (`D-09`) | Deferred to Week 4 backend authorization service | `scripts/score_validation.py` (`DEFERRED`) |
| `TC-09` | LLM hallucinated ID | Engine guard `resolve_ids()` tested; LLM extraction guard deferred to Week 3 | `tests/test_impact.py` |
| `TC-10` | Reviewer requests rework | Deferred to Week 3 LangGraph checkpoint resume | — |

## Determinism, Fixtures, and Guardrails

- **Isolated Temporary DBs (C-08):** Session-scoped `clean_db` / `clean_database_path` and `defect_db` / `defect_database_path` fixtures in `tests/conftest.py` build fresh SQLite files under pytest's `tmp_path_factory`, paired with `AS_OF = 2026-06-01` and session-scoped snapshot/graph fixtures.
- **No Label Leakage (W2-05):** `tests/test_no_label_leakage.py` enforces that `app/` never reads `expected_impacts/`, `defect_manifest.json`, or scenario record IDs.
- **Reproducibility & Golden Files (NFR-05):** `tests/test_determinism.py` asserts identical canonical JSON and SHA-256 hashes across repeated runs. Golden files in `tests/golden/` are strictly a regression guard, not proof of correctness; any update requires regenerating with `python -m scripts.generate_golden` and reviewing the full diff.
- **Coverage Target (W2-11):** At least 85% line coverage across `app/graph_engine` and `app/validation` via `pytest --cov=app/graph_engine --cov=app/validation --cov-report=term-missing`.
