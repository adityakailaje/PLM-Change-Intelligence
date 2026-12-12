# Impact Label Errata

Expected-impact labels are frozen. Any correction must be recorded here with a date, reason, and before/after values; score reports must show results against both the original and corrected labels.

## 2026-12-12: ECR-037 BOM-parent classifications

- Decision: correct two `link_basis` values from `direct` to `derived`.
- Reason: `SA-INSHAFT-001` and `SA-OUTSHAFT-001` are reached through `BOM-005` and `BOM-009`. Under `docs/impact_rules.md`, direct findings require a stored item-to-record relationship or a `SupplierPart` lookup; structural where-used parents are derived.
- Before: `SA-INSHAFT-001` = `direct`; `SA-OUTSHAFT-001` = `direct`.
- After: `SA-INSHAFT-001` = `derived`; `SA-OUTSHAFT-001` = `derived`.
- Evidence: BOM rows `BOM-005` and `BOM-009`; scenario rationale already describes both records as structural parents.
- Label history: the complete pre-errata ECR-037 label is preserved at `docs/evidence/week2/label_versions/original/ECR-037.json`. No holdout label was changed.
- Review note: this owner decision was prepared under the user's explicit delegation. It is not an independent second-person review.

## 2026-12-12: D-05 BOM-CYCLE manifest records

- Decision: remove `BOM-907` from the expected `records` set for `D-05` (`BOM-CYCLE`).
- Reason: `BOM-907` is the parent attachment line (`GEARBOX-ASSY-900.A` -> `SA-FIX-A-900.A`), not an edge inside the strongly connected component (`SA-FIX-A-900.A` <-> `SA-FIX-B-900.A`), as stated in the manifest's own `description` ("GEARBOX-ASSY-900.A contains SA-FIX-A-900.A through BOM-907; BOM-902 and BOM-903 form the cycle SA-FIX-A-900.A to SA-FIX-B-900.A to SA-FIX-A-900.A"). Under `docs/validation_rules.md`, `BOM-CYCLE` reports the cycle's strongly connected component members and involved BOM-line IDs (`BOM-902`, `BOM-903`).
- Before: `D-05.records` = `["SA-FIX-A-900.A", "SA-FIX-B-900.A", "BOM-902", "BOM-903", "BOM-907"]`.
- After: `D-05.records` = `["SA-FIX-A-900.A", "SA-FIX-B-900.A", "BOM-902", "BOM-903"]`.
- Evidence: `data/seed/defects/05_bom_lines.csv` (`BOM-902`, `BOM-903`, `BOM-907`) and `data/seed/defect_manifest.json` (`D-05.description`).
- Manifest preservation: `data/seed/defect_manifest.json` is left untouched per `AGENTS.md`; `scripts/score_validation.py` reports scores against both the original manifest and the errata-corrected manifest.
