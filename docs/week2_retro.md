# Week 2 Retrospective

## Done

- Built deterministic, snapshot-only impact and static-validation engines with
  configured rules and scoped readiness.
- Added temporary clean/defect DB fixtures, canonical-run checks, primary
  scenario golden files, API coverage and optional Hypothesis DAG properties.
- Exposed multilevel where-used and static validation reports, and captured
  the `/docs` API screenshot.
- Added the scenario CLI summary and generated raw/corrected impact and
  validation scorecards from a detached clean checkout.
- Recorded per-record scoring errors, validation counts, local traversal
  timings and limitations in `docs/week2_results.md`.

## Slipped

- Scoring differences remain: confirmed impacts include false positives in
  ECR-031 and the ECR-038 holdout; conditional precision/recall are low and
  sample-sensitive. No unverified labels, relationships, or policy changes
  were introduced to conceal those differences.
- The source problem statement is absent from this checkout, so exact captions
  for C-01 to C-07 and C-10 to C-11 remain TODO in the v1.2 change note.
- Fresh-clone verification, dependency scratch-environment verification,
  Ollama model verification, second-person review, merge and release tagging
  remain outstanding until performed.

## Surprises

- With around ten expected records per scenario, one missed record materially
  shifts recall; pooled and per-scenario averages tell different stories.
- The validation scorer catches the D-05 record-list mismatch: 7/8 against the
  original manifest and 8/8 after the documented erratum, with zero clean
  findings or collateral findings.
- The scorer's output is deterministic but the classifications and reviewer
  assignments are policy choices rather than proof of engineering correctness.

## Risks for Week 3

- Keep the frozen ECR-038 holdout out of policy tuning.
- Review and resolve each cause in the error analysis with scenario/record
  references; do not invent missing records or silently rewrite labels.
- Keep authorization and state transitions in backend services, not prompts
  or UI; D-09 remains deferred until the Week 4 authorization workflow.
- Verify LangGraph persistence/interrupt behavior, vector-store reproducibility,
  local model availability and resource usage before integrating Week 3 code.
- The local timing measurements and synthetic seed do not establish production
  scale or technical adequacy.
