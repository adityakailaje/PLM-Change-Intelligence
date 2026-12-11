# Rules for AI coding assistants in this repository

Project: E-CIA, a mini-PLM engineering-change prototype. Synthetic data only.

- `docs/data_dictionary.md` is the single source of truth for tables, fields and IDs.
- Never invent record IDs, revisions, BOM lines or relationships in `data/seed`.
- Never edit `data/seed`, `data/change_scenarios` or `defect manifest.json` unless the task explicitly says so.
- Use SQLAlchemy 2.x declarative style and Pydantic v2.
- The adapter layer (`app/plm/adapter.py`) must not import SQLAlchemy.
- Authorization and state transitions are enforced in backend services, never in prompts or UI.
- If something is ambiguous, add a TODO comment instead of guessing.
- Every change must keep `pytest -q` and `ruff check .` passing.
