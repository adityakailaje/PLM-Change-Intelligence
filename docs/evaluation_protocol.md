# Impact Evaluation Protocol

This protocol defines ground-truth labels and scoring for the scenario evaluation in problem statement Section 15. Expected-impact files belong in `data/change_scenarios/expected_impacts/` and must be authored from the scenario specification and authoritative synthetic PLM relationships, never from detector output.

## Expected-Impact Labels

Create one label row for each expected finding. Use only record IDs present in the synthetic PLM data; never create a label for an unresolved or invented ID.

| Field | Required convention |
| --- | --- |
| `record_id` | Exact, existing PLM record identifier for the impacted item, revision, document, process, quality, supplier or configuration record. |
| `link_basis` | `direct` for a stored direct relationship; `derived` for a deterministic traversal/rule result; `conditional` for a plausible impact that needs engineering review or additional evidence. This field describes the relationship/evidence basis, not whether a revision is required. |
| `revision_need` | `confirmed` when a revision/update is established as necessary; `review_required` when a reviewer must decide. This is independent of `link_basis`. |
| `reviewer_function` | Primary accountable review function: `design`, `manufacturing`, `quality` or `procurement_supplier`. Choose the function responsible for the decision; workflow coordination is not a substitute for functional review. |

Example label shape (placeholders except for the illustrative record):

```json
{
  "record_id": "<existing PLM record ID>",
  "link_basis": "direct | derived | conditional",
  "revision_need": "confirmed | review_required",
  "reviewer_function": "design | manufacturing | quality | procurement_supplier"
}
```

For example, `PP-CAST-001` has `link_basis: direct` when its stored relationship to the changed housing is confirmed, and `revision_need: review_required` when a manufacturing reviewer must determine whether the casting plan needs revision. Do not label it `conditional` merely because the need to revise it is not yet confirmed. Keep a short rationale and source relationship/document reference with each row so another reviewer can reproduce the label.

## Scoring

Report metrics separately for each scenario and for these two classes:

- **Confirmed links:** findings whose `link_basis` is `direct` or `derived`.
- **Conditional recommendations:** findings whose `link_basis` is `conditional`.

`revision_need` does not move a finding between these scoring classes. Within each class, match expected and predicted impact tuples by `(record_id, link_basis, revision_need)`. Thus, a prediction with the correct record and link basis but the wrong revision need is not an exact match; a direct link with `review_required` remains in the confirmed-links class. Evaluate `reviewer_function` separately as routing correctness so it does not distort impact precision/recall.

For each scenario and class, calculate precision as `TP / (TP + FP)` and recall as `TP / (TP + FN)`. Report TP, FP and FN alongside each score. If a scenario has no expected labels for a class, report that class as `N/A`, not zero. Never combine confirmed links and conditional recommendations into one precision/recall score.

Report results in a per-scenario table with separate confirmed-link and conditional-recommendation precision/recall columns. Any aggregate across scenarios is supplementary and must state its averaging method; it must not hide a weak scenario or class.

## Label Review and Freeze

1. Annotate each scenario's expected impacts using this schema before writing or tuning Week 2 detection code.
2. Have a human reviewer verify every record ID, `link_basis`, `revision_need`, reviewer function and supporting source.
3. Freeze the reviewed label set before Week 2 detection implementation begins. Record the freeze date, reviewer and commit (or another immutable version identifier) alongside the evaluation results.
4. Do not change labels to improve detector scores. If a factual labeling error is found after the freeze, document the reason, reviewer and changed rows, create a new version while retaining the prior one, and rerun/report evaluation against the new version.
