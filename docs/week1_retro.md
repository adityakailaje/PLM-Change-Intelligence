# Week 1 Retrospective

## Done

- Defined the logical PLM schema, relationship and effectivity rules, ER model, and ADRs.
- Implemented SQLAlchemy models with SQLite foreign-key enforcement, Pydantic read models, and validated CSV seeding.
- Authored the synthetic core seed and deterministic filler data; clean and defect-overlay seeding produce repeatable counts.
- Added isolated structural defect fixtures and a nine-entry defect manifest, including the runtime-only unauthorized approval case.
- Authored expected-impact labels for ECR-024, ECR-031, and ECR-037 from the scenario specifications and stored relationships.
- Implemented the vendor-neutral adapter contract, SQLite mock adapter, FastAPI read routes, and focused unit/API tests.
- Full test suite and Ruff checks pass; API documentation is provided by FastAPI at `/docs`.

## Slipped

- The four-hour Day 7 estimate did not include reconciling all earlier schema, seed, and fixture decisions; that integration took additional iteration.
- Fresh-clone verification and release tagging are kept separate from local test evidence because a clone only proves the committed snapshot. Complete those after the reviewed changes are committed.
- Swagger and health screenshots are captured locally; refresh them against the committed snapshot before pushing the Week 1 tag.

## Surprises

- Filler BOM rows attach to the two subassemblies by design, so a full gearbox BOM contains more rows than the original core-only structure. Tests assert the expanded seeded count rather than the pre-filler count.
- SQLite can enforce foreign keys on application connections while the fixture loader temporarily bypasses them only through its separate built-in `sqlite3` connection.
- Scenario omissions are material: ECR-031 and ECR-037 remain in clarification, and their expected-impact files mark candidate records for review without inventing missing supplier, rationale, or effectivity facts.

## Risks for Week 2

- Have a human reviewer verify and freeze the impact labels before detector implementation; record the reviewer and immutable version under the evaluation protocol.
- Keep graph traversal date-aware and separate direct stored links from derived and conditional findings. Add regression tests before tuning detection against the frozen labels.
- Add backend authorization and audit enforcement before implementing ECO approval or release; the read-only Week 1 adapter is not an authorization boundary.
- Treat the current SQLite adapter as a mock integration. Verify any future live PLM adapter against the same Pydantic contract without leaking ORM types.
- The database is rebuilt from CSV and is intentionally not a migration-backed or production persistence solution.

## Week 1 exit checklist

| Item | Status |
| --- | --- |
| Fresh clone and quickstart | Pending committed-snapshot verification |
| Full pytest suite and Ruff | Passed locally |
| Process map and ECR/ECO state machines | Present |
| Role-permission matrix including `u_viewer` | Present |
| Data dictionary, ID registry and ER diagram | Present |
| ADR-001 through ADR-005 and v1.1 note | Present |
| Clean seed volumes and scenario IDs | Passed integrity tests |
| Defect overlay and nine-entry manifest | Passed overlay/manifest integrity tests |
| Expected impacts for all three scenarios | Authored; human review/freeze pending |
| Adapter and six API endpoints | Passed focused tests |
| Screenshots under `docs/evidence/week1/` | Captured locally; refresh on committed snapshot |
| AI usage log | Updated |
| `v0.1-week1` tag and push | Pending committed-snapshot verification |
