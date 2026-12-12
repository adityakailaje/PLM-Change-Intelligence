# Week 2 Results and Close-out

## Evaluation basis

The raw baseline was generated from a clean detached checkout at `96305b9`.
Final metrics were generated after reviewing the errors and applying the
ECR-031/ECR-037 policy changes below. Both use `as_of=2026-06-01` and the
clean seeded snapshot. ECR-038 was not used to select policy changes and
remains the holdout. `impact_scorecard_raw.md` preserves original labels and
the pre-review policy; `impact_scorecard_final.md` uses corrected ECR-037
labels and the revised policy. The validation scorer reports original and
errata-corrected manifest matching. Full scorecard tables, hashes, and
attribute details are retained in `docs/evidence/week2/`.

## Per-scenario results

`Expected`, `found`, TP, FP, and FN are counts. Precision and recall are
reported separately for confirmed (`direct` or `derived`) and conditional
findings. `n/a` denotes a zero denominator.

### Raw baseline (original labels and pre-review policy)

These values reproduce the preserved baseline in
`docs/evidence/week2/impact_scorecard_raw.md`.

| Scenario | Scope | Expected | Found | TP | FP | FN | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ECR-024 | Confirmed | 11 | 11 | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-024 | Conditional | 2 | 1 | 1 | 0 | 1 | 1.000 | 0.500 |
| ECR-031 | Confirmed | 7 | 12 | 7 | 5 | 0 | 0.583 | 1.000 |
| ECR-031 | Conditional | 1 | 1 | 0 | 1 | 1 | 0.000 | 0.000 |
| ECR-037 | Confirmed | 11 | 11 | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-037 | Conditional | 1 | 2 | 1 | 1 | 0 | 0.500 | 1.000 |
| ECR-038 (holdout) | Confirmed | 9 | 11 | 9 | 2 | 0 | 0.818 | 1.000 |
| ECR-038 (holdout) | Conditional | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 |

### Raw aggregate scores

| Scope | Pooled TP | FP | FN | Pooled precision | Pooled recall | Mean scenario precision | Mean scenario recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 41 | 9 | 2 | 0.820 | 0.953 | 0.824 | 0.950 |
| Confirmed | 38 | 7 | 0 | 0.844 | 1.000 | 0.850 | 1.000 |
| Conditional | 3 | 2 | 2 | 0.600 | 0.600 | 0.625 | 0.625 |

### Final policy and corrected-label results

These values reproduce `docs/evidence/week2/impact_scorecard_final.md`.

| Scenario | Scope | Expected | Found | TP | FP | FN | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ECR-024 | Confirmed | 11 | 11 | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-024 | Conditional | 2 | 1 | 1 | 0 | 1 | 1.000 | 0.500 |
| ECR-031 | Confirmed | 7 | 7 | 7 | 0 | 0 | 1.000 | 1.000 |
| ECR-031 | Conditional | 1 | 0 | 0 | 0 | 1 | n/a | 0.000 |
| ECR-037 | Confirmed | 11 | 11 | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-037 | Conditional | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 |
| ECR-038 (holdout) | Confirmed | 9 | 11 | 9 | 2 | 0 | 0.818 | 1.000 |
| ECR-038 (holdout) | Conditional | 1 | 1 | 1 | 0 | 0 | 1.000 | 1.000 |

The final scorecard's overall table reports the authoritative per-scope
measurements. For the holdout, confirmed expected is 9 and found is 11: the
report has 9 TP, 2 FP, and 0 FN, so confirmed recall is 1.000 (9/9).

### Final aggregate scores

Both aggregation methods are reported; pooled values weight each record
equally across scenarios, while the per-scenario mean gives each scenario
equal weight. Undefined per-scenario precision values (`n/a`) are omitted
from the precision mean.

| Scope | Pooled TP | FP | FN | Pooled precision | Pooled recall | Mean scenario precision | Mean scenario recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 41 | 2 | 2 | 0.953 | 0.953 | 0.958 | 0.950 |
| Confirmed | 38 | 2 | 0 | 0.950 | 1.000 | 0.955 | 1.000 |
| Conditional | 3 | 0 | 2 | 1.000 | 0.600 | 1.000 | 0.625 |

### Attribute agreement on true positives

| Scenario | link_basis | revision_need | reviewer_function |
| --- | ---: | ---: | ---: |
| ECR-024 | 12/12 (1.000) | 12/12 (1.000) | 12/12 (1.000) |
| ECR-031 | 7/7 (1.000) | 7/7 (1.000) | 6/7 (0.857) |
| ECR-037 | 12/12 (1.000) | 12/12 (1.000) | 12/12 (1.000) |
| ECR-038 holdout | 10/10 (1.000) | 10/10 (1.000) | 10/10 (1.000) |

The holdout row is shown adjacent to, but not mixed into, the three policy
review scenarios. No policy tuning was performed on ECR-038.

## Record-level error analysis

Each line gives a record, scenario, and one cause class. The first table lists
final residual errors; the second records raw-baseline errors resolved by the
reviewed policy update. No supported data-error cause was identified. The
ECR-037 `SA-INSHAFT-001` and `SA-OUTSHAFT-001` basis mismatch in original
labels is corrected only in the label errata and is not an FP/FN in the final
comparison.

| Record | Scenario | Error | Cause class | Explanation |
| --- | --- | --- | --- | --- |
| `SUP-CAST-001` | ECR-024 | FN | Policy gap | Scenario asks for conditional supplier communication; no item-to-document link establishes this record, and the policy has no evidence-based conditional route. |
| `SPEC-MAT-STL-002` | ECR-031 | FN | Policy gap | Proposed grade is present in an unlinked specification; scenario input does not identify it and fuzzy/title matching is intentionally not used. |
| `SPEC-HT-001` | ECR-038 (holdout) | FP | Policy gap | Generic dimensional `specified_by` selection cannot distinguish whether this heat-treatment specification applies to the face-width-only change. |
| `SPEC-MAT-STL-001` | ECR-038 (holdout) | FP | Policy gap | Generic dimensional `specified_by` selection over-includes this material specification for the face-width-only holdout. |

| Record | Scenario | Raw FP resolved | Cause class | Reviewed resolution |
| --- | --- | --- | --- | --- |
| `CFG-HD-001` | ECR-031 | Yes | Policy gap | Disabled where-used propagation for material changes; scenario scope does not request BOM/configuration ancestors. |
| `CFG-STD-001` | ECR-031 | Yes | Policy gap | Same material-change scope decision. |
| `GEARBOX-ASSY-001` | ECR-031 | Yes | Policy gap | Same material-change scope decision. |
| `GEARBOX-ASSY-002` | ECR-031 | Yes | Policy gap | Same material-change scope decision. |
| `SA-INSHAFT-001` | ECR-031 | Yes | Policy gap | Same material-change scope decision. |
| `WI-ASSY-001` | ECR-031 | Yes | Policy gap | Removed the conditional work-instruction rule from material changes; retained for ECR-037 where its label expects it. |
| `BEARING-001` | ECR-037 | Yes | Policy gap | Removed the absence rule that emitted the change target itself; the separate conditional work-instruction candidate remains. |

The earlier raw analysis called `WI-ASSY-001` an engine bug. Review of the
configurable rule boundary showed that the issue was its application to the
material-change policy, not nondeterministic engine behavior; it is
reclassified as a policy gap and resolved by policy configuration. No data
error was supported, so no source relationship or record was invented. Label
changes go only through `docs/label_errata.md` (ADR-012); policy changes stay
in the policy configuration and are rescored.

## Validation scorecard

- Clean snapshot: **0 issues**.
- Static defects, original manifest: **7/8** (D-05 record-list disagreement).
- Static defects, after the documented D-05 erratum: **8/8** detected and
  correctly classified by rule and severity.
- Runtime authorization defect D-09: **deferred** to Week 4.
- Collateral issues within the defect fixture: **0**.
- False positives outside the fixture region: **0**.

See `docs/evidence/week2/validation_scorecard.md` for all records and labels.

## Timing

The reproducible local traversal measurements (Python 3.14.7, clean graph
built before timing, 20 repetitions) are:

| Operation | Median | Worst |
| --- | ---: | ---: |
| Full BOM explosion | 0.3391 ms | 2.0712 ms |
| Housing where-used | 0.0205 ms | 0.0692 ms |

These are local operation timings, not an end-to-end API or production-scale
benchmark. Scorer wall-clock timings were not instrumented and are not claimed.

## Limitations

**The same person wrote the labels and the impact policy.** These scores show
how consistently the engine applies that policy to those labels; they are not
an independent check that either one is correct. A second reviewer checking
the labels would make the evaluation stronger. The ECR-038 holdout and the
planned ECR-9xx scenarios in Week 4 reduce the risk of tuning only to the
scored examples, but do not replace independent review.

There are only three policy-review scenarios and one holdout, and all use
synthetic data. The sample is small: with around ten expected records per
scenario, one miss can shift recall by about ten percentage points.
Conditional metrics are especially unstable. **Do not generalise these results
to live PLM systems or real engineering data.**

An impact finding means **“review this record.”** It does not mean the
proposed change is acceptable, necessary, safe, or approved. The prototype
does not establish engineering adequacy or production readiness, and it does
not authorize an engineering change.

## Reproduction

From a clean checkout:

```powershell
python -m scripts.score_impacts --label-version original --policy-path docs/evidence/week2/impact_policy_raw.yaml --output docs/evidence/week2/impact_scorecard_raw.md
python -m scripts.score_impacts --label-version corrected --output docs/evidence/week2/impact_scorecard_final.md
python -m scripts.score_validation --output docs/evidence/week2/validation_scorecard.md
```

The archived `impact_policy_raw.yaml` is needed to reproduce the pre-review
baseline; the second command uses current policy. The scorers do not read
labels from application code.
