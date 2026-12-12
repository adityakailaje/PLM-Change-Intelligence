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

## Week 2 additions

- `app/graph_engine` and `app/validation` consume `PLMSnapshot` objects only. No SQLAlchemy imports there.
- Application code must never read `data/change_scenarios/expected_impacts/` or `data/seed/defect_manifest.json`; only scorer scripts and tests may read these labels.
- Never hard-code scenario record IDs in `app/`. Behavior comes from data and policy configuration.
- Never edit expected impacts or the defect manifest to make a test pass. Label changes go through `docs/label_errata.md`.
- Engine output must be deterministic: sort everything that reaches output, take `as_of` as a parameter, and never call `datetime.now()` inside the engine.
