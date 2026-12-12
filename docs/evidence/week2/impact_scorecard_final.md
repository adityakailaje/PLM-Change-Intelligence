# Impact Scorecard Against Corrected Labels

These scores use the corrected labels and configured policy. Record IDs are normalized to their base IDs. `n/a` means the ratio denominator is zero, not perfect performance.

- Analysis date: `2026-06-01`
- Label set: `corrected`
- Snapshot hash: `1be18a2de063e4e60481adb47d5138357c7cfe7a90637a9281ad97e60289ff56`
- Policy hash: `ce196d49ec4340b6171a8bed1bc7be82f3a58d2f375f20e5567bdde7849ae111`

| Scenario | Scope | TP | FP | FN | Precision | Recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ECR-024 | all | 12 | 0 | 1 | 1.000 | 0.923 |
| ECR-024 | confirmed | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-024 | conditional | 1 | 0 | 1 | 1.000 | 0.500 |
| ECR-031 | all | 7 | 0 | 1 | 1.000 | 0.875 |
| ECR-031 | confirmed | 7 | 0 | 0 | 1.000 | 1.000 |
| ECR-031 | conditional | 0 | 0 | 1 | n/a | 0.000 |
| ECR-037 | all | 12 | 0 | 0 | 1.000 | 1.000 |
| ECR-037 | confirmed | 11 | 0 | 0 | 1.000 | 1.000 |
| ECR-037 | conditional | 1 | 0 | 0 | 1.000 | 1.000 |
| ECR-038 | all | 10 | 2 | 0 | 0.833 | 1.000 |
| ECR-038 | confirmed | 9 | 2 | 0 | 0.818 | 1.000 |
| ECR-038 | conditional | 1 | 0 | 0 | 1.000 | 1.000 |

## Pooled and Per-Scenario Mean

| Scope | Pooled TP | Pooled FP | Pooled FN | Pooled Precision | Pooled Recall | Mean Scenario Precision | Mean Scenario Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 41 | 2 | 2 | 0.953 | 0.953 | 0.958 | 0.950 |
| confirmed | 38 | 2 | 0 | 0.950 | 1.000 | 0.955 | 1.000 |
| conditional | 3 | 0 | 2 | 1.000 | 0.600 | 1.000 | 0.625 |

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

- link_basis: 12/12 (1.000)
- revision_need: 12/12 (1.000)
- reviewer_function: 12/12 (1.000)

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
- False positives: none

### ECR-037

- False negatives: none
- False positives: none

### ECR-038

- False negatives: none
- False positives: SPEC-HT-001, SPEC-MAT-STL-001

This corrected-label comparison uses the checked-in impact policy. Read it alongside the original-label raw baseline; ECR-038 was held out from policy changes.
