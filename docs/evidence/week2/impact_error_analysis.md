# Day 10 Impact Error Analysis

This review classifies every difference in the original-label raw scorecard. It does not tune the policy. Classification was prepared under the user's explicit delegation and is not an independent second-person review.

## Record-Level Differences

| Scenario | Record | Difference | Classification | Decision and evidence |
| --- | --- | --- | --- | --- |
| ECR-024 | `SUP-CAST-001` | False negative; expected conditional procurement review | Policy gap | The seed stores `SUP-CAST-001.A -> VND-001` (`REL-017`) but no item-to-document link from the housing. The scenario makes supplier communication conditional. Do not invent a relation or use fuzzy lookup; add a separate, evidence-based conditional rule only in a later policy version. |
| ECR-031 | `SPEC-MAT-STL-002` | False negative; expected conditional design review | Policy gap | The proposed grade names an unlinked specification, but the scenario input does not identify that record by ID and the engine intentionally does not match document titles. Retain the conditional label; do not infer identity from text. |
| ECR-031 | `SA-INSHAFT-001`, `GEARBOX-ASSY-001`, `GEARBOX-ASSY-002`, `CFG-STD-001`, `CFG-HD-001` | False positives; derived where-used findings | Policy gap (scope) | Traversal is structurally correct, but the generic where-used rule reports every ancestor for this material-change scenario. The request asks for linked material/supplier/process/inspection/validation records and is explicitly awaiting clarification. Narrowing this behavior requires a separately versioned policy decision. |
| ECR-031 | `WI-ASSY-001` | False positive; conditional manufacturing review | Engine bug | The rule is named `ancestor_document_family`, but the implementation selects every document of that family and appends it to any where-used path without establishing an ancestor relationship. Fix the predicate/path construction in a later engine change; do not relabel this as a policy disagreement. |
| ECR-031 | `SPEC-HT-001` | Reviewer mismatch; expected manufacturing, predicted design | Policy gap (routing) | The stored relationship is `specified_by` (`REL-011`), and the document is a manufacturing-owned heat-treatment specification. The v1 policy routes all `specified_by` records to design. A later policy version should distinguish ownership/record purpose rather than changing the frozen baseline. |
| ECR-037 | `BEARING-001` | False positive; conditional design review | Policy gap (scope) | The absence rule emits the changed target itself when no interchangeability document is found, although the missing evidence is not a separate PLM record. The scenario's conditional design review is represented by assembly-context findings; do not treat absence as proof that the target needs a finding. |
| ECR-037 | `SA-INSHAFT-001`, `SA-OUTSHAFT-001` | Expected `direct`, predicted `derived` | Label error; corrected by errata | BOM parents are structural where-used consequences, so `derived` is required by the finding definitions. Errata dated 2026-12-12 corrects these two `link_basis` values only; original labels are archived and both versions are scored. |
| ECR-037 | `SA-INSHAFT-001`, `SA-OUTSHAFT-001`, `GEARBOX-ASSY-001`, `GEARBOX-ASSY-002` | Reviewer mismatch; expected design, predicted procurement / supplier | Policy gap (routing) | The scenario asks for design review when interchangeability is unclear, but v1 routes all supplier-change where-used findings to procurement / supplier. Preserve the scenario's functional routing label and address conditional design routing in a later policy version. |
| ECR-038 | `SPEC-HT-001`, `SPEC-MAT-STL-001` | False positives; direct findings | Policy gap (scope) | Generic `specified_by` links are included for a dimensional change even though the frozen holdout changes only face width and excludes material/heat-treatment impacts. Relationship type alone is too coarse to decide semantic applicability. Do not tune against the holdout; preserve it for subsequent evaluation. |

No evidence supports a seed-data correction for these differences. No holdout label or policy rule was changed during this review. No `revision_need` mismatches were found. The sole erratum corrects ECR-037's classification vocabulary to match the documented meaning of BOM-derived impacts.

## Week 2 Close-out Review (ADR-014)

The raw rows above remain the pre-tuning baseline. After that baseline was
preserved, the owner accepted limited policy corrections for ECR-031 and
ECR-037, documented in ADR-014 and `docs/week2_results.md`. The ECR-031
`WI-ASSY-001` false positive is reclassified from the initial engine-bug
hypothesis to a policy-scope gap: the engine correctly applied the configured
rule, but the material-change policy should not have enabled that candidate.
The material-change where-used findings were also outside the expected scope.
The ECR-037 target-as-absence finding and supplier-parent routing were fixed in
policy. ECR-038 was not used for these decisions. The final scorecard retains
the unresolved ECR-024/ECR-031 conditional misses and the two ECR-038 false
positives; no source data was invented or modified.

## Routing Decisions Retained in the Raw Policy

The current policy keeps functional responsibility explicit: design for design definitions and structural review, manufacturing for process/instruction impacts, quality for inspection/certification, and procurement / supplier for sourcing and supplier records. The observed ECR-031 heat-treatment and ECR-037 supplier-change routing gaps are recorded above rather than silently changing the raw baseline. Every difference is classified as an engine bug, policy gap or label error; no data error was supported by the available source records.

## Reproducible Label Versions

- Original-label baseline: `python -m scripts.score_impacts --label-version original --output docs/evidence/week2/impact_scorecard_raw.md`
- Corrected-label comparison: `python -m scripts.score_impacts --label-version corrected --output docs/evidence/week2/impact_scorecard_errata.md`

The original ECR-037 label is preserved at `docs/evidence/week2/label_versions/original/ECR-037.json`. The ECR-038 holdout remains unchanged.
