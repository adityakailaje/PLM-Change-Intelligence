# Raw Impact Scorecard

These scores use the original labels without policy tuning. Record IDs are normalized to their base IDs. `n/a` means the ratio denominator is zero, not perfect performance.

- Analysis date: `2026-06-01`
- Label set: `original`
- Snapshot hash: `1be18a2de063e4e60481adb47d5138357c7cfe7a90637a9281ad97e60289ff56`
- Policy hash: `53595cda1b7d96bb74e3ff575c369fbd89ce0327c6bac027974cdafef560f216`

| Scenario | Scope | TP | FP | FN | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ECR-024 | all | 12 | 0 | 1 | 1.000 | 0.923 |
| ECR-024 | confirmed | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-024 | conditional | 1 | 0 | 1 | 1.000 | 0.500 |
| ECR-031 | all | 7 | 6 | 1 | 0.538 | 0.875 |
| ECR-031 | confirmed | 7 | 5 | 0 | 0.583 | 1.000 |
| ECR-031 | conditional | 0 | 1 | 1 | 0.000 | 0.000 |
| ECR-037 | all | 12 | 1 | 0 | 0.923 | 1.000 |
| ECR-037 | confirmed | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-037 | conditional | 1 | 1 | 0 | 0.500 | 1.000 |
| ECR-038 | all | 10 | 2 | 0 | 0.833 | 1.000 |
| ECR-038 | confirmed | 9 | 2 | 0 | 0.818 | 1.000 |
| ECR-038 | conditional | 1 | 0 | 0 | 1.000 | 1.000 |

## Pooled and Per-Scenario Mean

| Scope | Pooled TP | Pooled FP | Pooled FN | Pooled Precision | Pooled Recall | Mean Scenario Precision | Mean Scenario Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 41 | 9 | 2 | 0.820 | 0.953 | 0.824 | 0.950 |
| confirmed | 38 | 7 | 0 | 0.844 | 1.000 | 0.850 | 1.000 |
| conditional | 3 | 2 | 2 | 0.600 | 0.600 | 0.625 | 0.625 |

## Attribute Agreement on True Positives

### ECR-024

- link_basis: 12/12 (1.000)
- revision_need: 12/12 (1.000)
- reviewer_function: 12/12 (1.000)

### ECR-031

- link_basis: 7/7 (1.000)
- revision_need: 7/7 (1.000)
- reviewer_function: 6/7 (0.857)

### ECR-037

- link_basis: 10/12 (0.833)
- revision_need: 12/12 (1.000)
- reviewer_function: 8/12 (0.667)

### ECR-038

- link_basis: 10/10 (1.000)
- revision_need: 10/10 (1.000)
- reviewer_function: 10/10 (1.000)

## Record-Level Differences

### ECR-024

- False negatives: SUP-CAST-001
- False positives: none

### ECR-031

- False negatives: SPEC-MAT-STL-002
- False positives: CFG-HD-001, CFG-STD-001, GEARBOX-ASSY-001, GEARBOX-ASSY-002, SA-INSHAFT-001, WI-ASSY-001

### ECR-037

- False negatives: none
- False positives: BEARING-001

### ECR-038

- False negatives: none
- False positives: SPEC-HT-001, SPEC-MAT-STL-001

This is the original-label raw baseline. Any later correction must be recorded in `docs/label_errata.md` and scored separately.
