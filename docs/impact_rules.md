# Impact Finding Definitions

This document defines the meaning and shape of impact findings. It does not define the change-type policy matrix; that matrix is maintained separately in `data/config/impact_policy.yaml`.

## Finding classifications

`link_basis` describes how a record was selected:

- `direct`: one stored relationship or an item-level supplier-part row connects the changed item to the record.
- `derived`: a deterministic structural or relationship-chain consequence, including a where-used ancestor, product configuration, or supplier reached through a stored document link.
- `conditional`: a policy rule or absence rule identifies a candidate that requires engineering judgement and is not established by a stored dependency.

`revision_need` is either `confirmed` or `review_required`. `confirmed` means the linked record must be updated for the stated change; `review_required` means a reviewer must decide whether a revision is needed. It is not a technical-adequacy decision.

## Finding shape and aggregation

Each finding identifies one target record and includes its ECR, target ID and kind, `link_basis`, `revision_need`, evidence status, reviewer function, all known paths, a templated rationale, structured evidence references, and an optional policy-rule ID. Reviewer status begins as `pending`. A narrative may be added later from retrieved evidence.

There is exactly one finding per target record. If several rules or paths reach the same record, the engine keeps every distinct path and evidence reference. Classification precedence is `direct` over `derived` over `conditional`; the higher-precedence classification supplies the finding's classification and associated reviewer/revision decision.

Evidence status distinguishes verified structured links, rule-generated candidates, retrieved document evidence, and unverified hypotheses. Evidence references identify stored relationship IDs, BOM-line IDs, or the composite supplier-part key. A conditional finding without a stored link has no fabricated evidence reference and carries its policy-rule ID.

Findings are sorted deterministically and receive stable IDs scoped to the ECR. They never contain a pass, fail, acceptable, readiness, or implementation verdict. Impact analysis identifies records for human review; it does not authorize or approve a change.

## Day 10 Policy and Routing Decisions

The policy in `data/config/impact_policy.yaml` is the explicit v1 choice for the four scored scenarios:

- Dimensional changes select linked design definitions, specifications, manufacturing plans, inspection plans, validation evidence and work instructions. Design owns design-definition and validation review; manufacturing owns process and instruction review; quality owns inspection review.
- Material changes select linked design, specification, process, inspection, purchase and certificate records, plus time-effective supplier-part records. Routing follows the accountable function represented by each selected relationship category.
- Supplier changes select purchase, inspection, certificate and specification links, supplier-part records, and where-used parents. Procurement / supplier is the default routing for supplier-change structural impacts; quality owns inspection and certificate checks.
- Where-used parents and configuration roots are derived, not direct. Stored document chains can extend impacts to a supplier. Work-instruction and missing-interchangeability candidates remain conditional because no stored relation proves them.
- No name-based or fuzzy matching is used to infer a missing link. Unlinked candidate documents require explicit evidence or human review.

These are policy choices, not independently validated engineering conclusions. The raw mismatch decisions are recorded in `docs/evidence/week2/impact_error_analysis.md`. ADR-014 records the narrowly scoped, post-baseline changes and requires the raw baseline to remain reproducible; future policy changes must be versioned and rescored separately.

## Week 2 scoring review

Following the raw scorecard, the checked-in policy was revised for two
training scenarios while leaving holdout ECR-038 untouched:

- Material changes do not expand to where-used parents/configuration roots;
  ECR-031's expected package is its directly linked design, specification,
  process, inspection and supplier records. This removes the five structural
  false positives recorded in `docs/week2_results.md`.
- Material-change policy omits the work-instruction candidate rule because
  ECR-031 does not call for an assembly-instruction review. Supplier-change
  policy retains its conditional work-instruction candidate for ECR-037.
- Supplier-change where-used item-revision ancestors route to design;
  configuration nodes remain procurement/supplier review.
- The missing-interchangeability absence rule no longer emits the changed
  bearing revision itself as an impact record. The conditional work-instruction
  candidate remains visible as a separate review candidate.

These changes are policy choices based on the three policy-review scenarios,
not independent proof of engineering correctness. `impact_scorecard_raw.md`
retains the pre-review baseline, `impact_scorecard_final.md` reports the
current policy, and ECR-038 remains the holdout.
