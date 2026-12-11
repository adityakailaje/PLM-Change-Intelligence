# AI Usage Log

Record substantive AI assistance used for project work. Review generated changes before accepting them.

| Date | Work item | AI assistance | Validation / review |
| --- | --- | --- | --- |
| 2026-12-11 | Week 1 scaffold and project setup | Created repository structure, dependency files, and project hygiene documentation. | `pip check` and `ruff check .` passed; `pytest -q` found no tests. Human review pending. |
| 2026-12-12 | Week 1 seed, evaluation ground truth, adapter and API | Assisted with synthetic seed/filler implementation, scenario impact labels, defect manifest, SQLAlchemy-backed mock adapter, FastAPI read endpoints, tests, and documentation. | Human-authored labels are marked for independent review before freeze. Full local `pytest -q` and `ruff check .` run after Day 7 changes. |
