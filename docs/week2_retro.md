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

- The raw baseline includes six ECR-031 false positives and one ECR-037 false
  positive. The reviewed policy removed those findings; two confirmed false
  positives remain in the ECR-038 holdout. Conditional false negatives remain
  and are recorded per record in `docs/week2_results.md`.
- The source problem statement is absent from this checkout, so exact captions
  for C-01 to C-07 and C-10 to C-11 remain TODO in the v1.2 change note.
- Ollama model verification could not be performed because Ollama was not
  installed or responding in the environment. Independent second-person label
  review remains outstanding.

## Release close-out verification

- Fresh-clone quickstart checks, dependency scratch-environment checks, merge
  to `main`, and the `v0.2-week2` release tag were completed.
- The repository does not contain the authoritative thirteen-item Week 2
  exit-criteria checklist. The C-01 through C-11 change-note captions are
  incomplete as noted above. Therefore, this evidence does **not** support a
  claim that all thirteen criteria have been individually verified. Supply
  the authoritative checklist and map each item to evidence before making
  that claim.
- The remaining external verification gaps are Ollama and independent
  second-person label review; see `docs/week2_results.md` for evaluation
  limitations.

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
