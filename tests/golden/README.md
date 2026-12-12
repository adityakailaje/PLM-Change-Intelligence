# Golden Scenario Reports

These files store canonical JSON outputs from `analyse_change` for the three primary scenarios (`ECR-024`, `ECR-031`, `ECR-037`) at `as_of = 2026-06-01`.

**Golden files are a regression guard, not evidence of correctness.** They detect unintended output drift across commits; correctness is measured separately by `scripts/score_impacts.py` against `data/change_scenarios/expected_impacts/`.

## Regenerate Command

```powershell
python -m scripts.generate_golden
```

## Review Rule

Any commit that changes a file under `tests/golden/` must inspect and review the full diff (`git diff tests/golden/`) to confirm every changed field, hash, path, or classification is intentional.
