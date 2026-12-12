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
