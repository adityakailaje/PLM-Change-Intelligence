# Validation Defect Manifest Scorecard

- Analysis date: `2026-06-01`
- Clean snapshot hash: `1be18a2de063e4e60481adb47d5138357c7cfe7a90637a9281ad97e60289ff56`
- Defect snapshot hash: `91d79d80fd70d5bd543313efa607ff6d4873a960734edf24c21824d60a870f51`
- Clean-seed issues: `0`
- Original manifest static defects detected: `7 / 8` (D-05 misses `BOM-907` per `docs/label_errata.md`)
- Errata-corrected static defects detected: `8 / 8`
- Static defects correctly classified (rule + severity): `8 / 8`
- Runtime defects deferred to Week 4 (C-09): `1`
- Collateral findings inside fixture region: `0`
- False positives outside fixture region: `0`

## Manifest Results

| Defect | Category | Stage | Expected Rule | Expected Severity | Status | Matched Records |
| --- | --- | --- | --- | --- | --- | --- |
| D-01 | MISSING_BOM_CHILD | static | `BOM-MISSING-CHILD` | BLOCK | DETECTED | BLOCK: BOM-900, GEARBOX-ASSY-900.A, PART-GHOST-999 |
| D-02 | OBSOLETE_REVISION_USE | static | `REV-OBSOLETE-USE` | BLOCK | DETECTED | BLOCK: BOM-901, FIX-PIN-001.A, GEARBOX-ASSY-900.A |
| D-03 | STALE_DRAWING_LINK | static | `REV-DOC-MISMATCH` | WARN | DETECTED | WARN: DRW-FIX-001.B, FIX-PLATE-001.A, FIX-PLATE-001.B, REL-900 |
| D-04 | EFFECTIVITY_OVERLAP | static | `EFF-OVERLAP` | BLOCK | DETECTED | BLOCK: FIX-BRKT-001.A, FIX-BRKT-001.B |
| D-05 | BOM_CYCLE | static | `BOM-CYCLE` | BLOCK | DETECTED | BLOCK: BOM-902, BOM-903, SA-FIX-A-900.A, SA-FIX-B-900.A |
| D-06 | STALE_INSPECTION_PLAN | static | `QUAL-STALE-PLAN` | WARN | DETECTED | WARN: FIX-PLATE-001.B, IP-FIX-001.A, REL-901 |
| D-07 | INVALID_BOM_QUANTITY | static | `BOM-QTY-INVALID` | BLOCK | DETECTED | BLOCK: BOM-904, FIX-PLATE-001.B, GEARBOX-ASSY-900.A |
| D-08 | DUPLICATE_BOM_LINE | static | `BOM-DUPLICATE` | WARN | DETECTED | WARN: BOM-905, BOM-906, FIX-BRKT-001.A, GEARBOX-ASSY-900.A |
| D-09 | UNAUTHORIZED_APPROVAL | runtime | `AUTH-DENIED` | REJECT | DEFERRED | deferred to Week 4 runtime authorization |

## Collateral Findings Inside Fixture Region

None.

## False Positives Outside Fixture Region

None.
