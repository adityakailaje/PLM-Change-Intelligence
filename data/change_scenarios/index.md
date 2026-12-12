# Planned ECR Scenario Index

Additional validation and boundary-case scenarios. The three primary scenarios remain `ECR-024`, `ECR-031` and `ECR-037`; these additional IDs do not add seed records or invent PLM record IDs.

- `ECR-038` - Input gear face-width change; Week 2 impact holdout labelled before the impact policy was written.
- `ECR-901` - Unknown or ambiguous part identifier; request clarification instead of fuzzy-matching or inventing an item (Section 7.4; TC-04).
- `ECR-902` - Missing change reason; pause for clarification before impact analysis (Section 7.4; TC-05).
- `ECR-903` - Obsolete drawing linked to a current product revision; flag the revision inconsistency (Section 7.4; TC-07).
- `ECR-904` - BOM cycle introduced; detect the cycle and block ECO readiness (Section 7.4; TC-06).
- `ECR-905` - User without approval rights attempts an ECO decision; reject server-side and audit the attempt (Section 7.4; TC-08).
- `ECR-906` - LLM proposes an identifier absent from the PLM store; discard it as unverified and log it (Section 7.4; TC-09).
- `ECR-907` - Reviewer requests ECO rework; resume in rework without creating an approved ECO (Section 7.4; TC-10).
- `ECR-908` - BOM line references a missing child item; report the structural data defect and block readiness (Section 7.4).
- `ECR-909` - BOM line has a zero or negative quantity; fail deterministic BOM validation.
- `ECR-910` - Duplicate or conflicting BOM lines exist for the same parent-child relationship; report the conflict.
- `ECR-911` - BOM line references a missing item revision; report the unresolved revision reference.
- `ECR-912` - Active assembly references an obsolete or unreleased child revision; flag lifecycle inconsistency.
- `ECR-913` - Two active revisions have conflicting effectivity; block readiness until resolved.
- `ECR-914` - Proposed change value is missing; request clarification before drafting an ECO.
- `ECR-915` - Housing thickness change has uncertain casting or machining consequences; retain those impacts as conditional pending manufacturing review.
- `ECR-916` - Input gear material-grade change lacks supplier or heat-treatment evidence; require the applicable procurement and manufacturing reviews without inferring material suitability.
- `ECR-917` - Bearing supplier change lacks interchangeability evidence; route procurement and quality reviews and request design review if compatibility remains uncertain.
- `ECR-918` - ECO approval is attempted while a required functional approval or blocking validation remains outstanding; reject the transition.
