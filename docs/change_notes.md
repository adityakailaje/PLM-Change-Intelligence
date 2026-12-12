# Change Notes

## v1.1 - Problem Statement Findings

Date: 2026-12-12

This note maps the Week 1 plan's F-01 through F-13 findings to the problem-statement area they concern and records the corresponding v1.1 decision or documentation change. These are specification and design resolutions; listing a finding does not claim that every related seed-data or application implementation task is complete.

| Finding | Problem statement scope | v1.1 change or resolution |
| --- | --- | --- |
| F-01 | LLM/provider and cost assumptions | Use a local Ollama model as the default; a free hosted model is only an optional fallback. A provider-agnostic interface may support paid APIs, but the demo must not depend on them. |
| F-02 | Sections 7.1, 10.3 and 14.1; expected-impact labels | Standardize the canonical top-level assembly ID as `GEARBOX-ASSY-001`; retain `ASM-GBX-001` only as a source alias. Maintain one registry in [data_dictionary.md](./data_dictionary.md). |
| F-03 | Table 7.1; supplier and document IDs | Treat `SUP-CAST-001` as a supplier-specification document ID. Reserve `VND-` IDs, such as `VND-001`, for supplier records. |
| F-04 | Where-used, Scenario C, FR-07 and Section 11.1 | Add `ProductConfiguration` and `ConfigurationItem` to represent date-effective variants and their selected item revisions. See ADR-005 and ADR-006 in [decisions.md](./decisions.md). |
| F-05 | Section 10.3, FR-06 and AC-02 | Require a multilevel BOM and where-used traversal, including input-shaft and output-shaft subassemblies, so shared components can be found through more than one path. `BOMLine` remains the sole stored BOM structure. |
| F-06 | Revision-level document links; defect D-03 | Connect design-document links from `ItemRevision` to `DocumentRevision`, allowing stale or mismatched links to be detected. See ADR-008 in [decisions.md](./decisions.md). |
| F-07 | `ItemRevision` and `BOMLine` effectivity | Use date-based effectivity only. BOM-line effectivity governs structure; item-revision effectivity governs the current revision, with at most one effective `Released` revision per item on any date. See ADR-002 in [decisions.md](./decisions.md). |
| F-08 | TC-06 and structural validation fixtures | Isolate intentionally defective records in the `GEARBOX-ASSY-900` fixture, loaded only with `--with-defects`; keep the clean seed valid. See ADR-003 in [decisions.md](./decisions.md). |
| F-09 | Database foreign-key enforcement and defect import | Keep foreign keys enabled for normal application connections. Limit disabled enforcement to the dedicated defect-overlay import connection. See ADR-004 in [decisions.md](./decisions.md). |
| F-10 | Table 7.1 impact labels | Represent impact basis (`direct`, `derived`, `conditional`) separately from revision need (`confirmed`, `review_required`) in `ImpactFinding`. |
| F-11 | Evaluation protocol and precision/recall | Score confirmed links (`direct` and `derived`) separately from conditional recommendations, report by scenario, and freeze expected labels before detection implementation. See [evaluation_protocol.md](./evaluation_protocol.md). |
| F-12 | Section 10.4 synthetic-data volumes | Prioritize scenario-critical records, then use deterministic generation for remaining data rather than hand-authoring the full target volume. This is a data-generation task, not a claim that those volumes are already present. |
| F-13 | Reference [2] bibliographic metadata | Correct the reference to distinguish its May 2021 online publication from its 2022 print publication in *International Journal of Production Research*, volume 60, issue 11, pages 3339-3359. |

## v1.2 - Week 2 Engine and Evaluation

Date: 2026-12-12

The source problem statement containing the detailed C-01 through C-11
captions is not present in this checkout. Per the repository's no-guessing
rule, this note preserves the complete requested finding-ID range without
inventing wording; map the exact captions from the authoritative statement
before treating these IDs as resolved.

| Finding | v1.2 status |
| --- | --- |
| C-01 | TODO: confirm exact source caption and acceptance evidence. |
| C-02 | TODO: confirm exact source caption and acceptance evidence. |
| C-03 | TODO: confirm exact source caption and acceptance evidence. |
| C-04 | TODO: confirm exact source caption and acceptance evidence. |
| C-05 | TODO: confirm exact source caption and acceptance evidence. |
| C-06 | TODO: confirm exact source caption and acceptance evidence. |
| C-07 | TODO: confirm exact source caption and acceptance evidence. |
| C-08 | Isolated clean and defect database test fixtures are session-scoped and use temporary SQLite files (`tests/conftest.py`). |
| C-09 | Static defect scoring covers D-01 through D-08; runtime authorization defect D-09 remains deferred to Week 4. |
| C-10 | TODO: confirm exact source caption and acceptance evidence. |
| C-11 | TODO: confirm exact source caption and acceptance evidence. |

Week 2 also adds deterministic snapshot-based impact and validation engines,
canonical regression reports, bounded graph traversal, scoped readiness, and
two read-only API operations. The final evaluation and known errors are
recorded in [week2_results.md](./week2_results.md).
