# AI Usage Log

Record substantive AI assistance used for project work. Review generated changes before accepting them.

| Date | Work item | AI assistance | Validation / review |
| --- | --- | --- | --- |
| 2026-12-11 | Week 1 scaffold and project setup | Created repository structure, dependency files, and project hygiene documentation. | `pip check` and `ruff check .` passed; `pytest -q` found no tests. Human review pending. |
| 2026-12-12 | Week 1 seed, evaluation ground truth, adapter and API | Assisted with synthetic seed/filler implementation, scenario impact labels, defect manifest, SQLAlchemy-backed mock adapter, FastAPI read endpoints, tests, and documentation. | Human-authored labels are marked for independent review before freeze. Full local `pytest -q` and `ruff check .` run after Day 7 changes. |
| 2026-12-12 | Day 8 snapshot and graph builder | Implemented path-isolated database setup, snapshot read models and adapter operation, deterministic NetworkX graph construction, missing-endpoint placeholders, and Mermaid rendering. | `pytest -q` (45 passed), `ruff check .`, repeatable clean/defect path seeds, and generated housing/bearing Mermaid graphs all passed. |
| 2026-12-12 | Day 9 BOM explosion and where-used | Implemented bounded, effectivity-aware downward and upward traversal, path formatting, quantity rollup, and deterministic BOM cycle inventory with regression tests. | `pytest -q` (54 passed) and `ruff check .` passed; `git diff --check` passed. Traversal tests cover housing/bearing paths, quantities, effectivity boundaries, caps, cycles, and adapter parity. |
| 2026-12-12 | Day 10 deterministic impact engine | Added the frozen ECR-038 holdout before policy design, typed impact inputs/reports and policy loader, deterministic analysis and ID resolution, scenario runner, leakage guard and raw scorer. | `pytest -q` (68 passed), `ruff check .`, and `git diff --check` passed. ECR-024 output shape verified; raw scorecard generated for ECR-024, ECR-031, ECR-037 and ECR-038 with mismatches recorded and no policy tuning. |
