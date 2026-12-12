"""Score static validation issues against data/seed/defect_manifest.json."""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from app.validation.engine import (
    DEFAULT_CONFIG_PATH,
    Issue,
    RuleContext,
    load_validation_config,
    run_validation,
)
from scripts.impact_runtime import clean_seed_graph, defect_seed_graph

DEFAULT_AS_OF = date(2026, 6, 1)
MANIFEST_PATH = Path("data/seed/defect_manifest.json")
DEFECTS_DIR = Path("data/seed/defects")
DEFAULT_OUTPUT_PATH = Path("docs/evidence/week2/validation_scorecard.md")
MANIFEST_ERRATA_RECORDS: dict[str, list[str]] = {
    "D-05": ["SA-FIX-A-900.A", "SA-FIX-B-900.A", "BOM-902", "BOM-903"],
}


@dataclass(frozen=True)
class ManifestMatch:
    defect_id: str
    category: str
    expected_rule_id: str
    expected_severity: str
    detection_stage: str
    expected_records: tuple[str, ...]
    status: str
    detected: bool | None
    correctly_classified: bool | None
    matched_issues: tuple[Issue, ...]


@dataclass(frozen=True)
class ValidationScorecard:
    as_of: date
    clean_snapshot_hash: str
    defect_snapshot_hash: str
    clean_issues: tuple[Issue, ...]
    defect_issues: tuple[Issue, ...]
    entries: tuple[ManifestMatch, ...]
    collateral_issues: tuple[Issue, ...]
    false_positives: tuple[Issue, ...]

    @property
    def static_entries(self) -> tuple[ManifestMatch, ...]:
        return tuple(
            entry for entry in self.entries if entry.detection_stage == "static"
        )

    @property
    def runtime_entries(self) -> tuple[ManifestMatch, ...]:
        return tuple(
            entry for entry in self.entries if entry.detection_stage != "static"
        )

    @property
    def static_detected_count(self) -> int:
        return sum(1 for entry in self.static_entries if entry.detected)

    @property
    def static_classified_count(self) -> int:
        return sum(1 for entry in self.static_entries if entry.correctly_classified)


def load_manifest(
    path: Path = MANIFEST_PATH, *, apply_errata: bool = False
) -> list[dict[str, Any]]:
    """Load the defect manifest JSON entries, optionally applying documented errata."""
    with path.open(encoding="utf-8") as manifest_file:
        data = json.load(manifest_file)
    if not isinstance(data, list):
        raise TypeError(f"defect manifest must be a JSON list: {path}")
    if not apply_errata:
        return data
    adjusted: list[dict[str, Any]] = []
    for entry in data:
        copy = dict(entry)
        defect_id = str(copy.get("defect_id"))
        if defect_id in MANIFEST_ERRATA_RECORDS:
            copy["records"] = list(MANIFEST_ERRATA_RECORDS[defect_id])
        adjusted.append(copy)
    return adjusted


def load_fixture_record_ids(
    defects_dir: Path = DEFECTS_DIR,
    manifest: list[dict[str, Any]] | None = None,
) -> frozenset[str]:
    """Collect all record IDs belonging to the isolated defect fixture region."""
    fixture_ids: set[str] = set()
    id_columns = {
        "item_id",
        "item_revision_id",
        "document_id",
        "document_revision_id",
        "bom_line_id",
        "parent_item_revision_id",
        "child_item_revision_id",
        "relationship_id",
        "source_item_revision_id",
        "source_document_revision_id",
        "target_document_revision_id",
        "target_supplier_id",
    }
    for csv_path in sorted(defects_dir.glob("*.csv")):
        with csv_path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                for col in id_columns:
                    value = (row.get(col) or "").strip()
                    if value:
                        fixture_ids.add(value)
    if manifest is not None:
        for entry in manifest:
            if entry.get("detection_stage") == "static":
                fixture_ids.update(entry.get("expected_missing", []))
    return frozenset(fixture_ids)


def score_issues(
    issues: list[Issue],
    manifest: list[dict[str, Any]],
    fixture_ids: frozenset[str],
    *,
    as_of: date,
    clean_snapshot_hash: str,
    defect_snapshot_hash: str,
    clean_issues: list[Issue],
) -> ValidationScorecard:
    """Grade validation issues against the manifest and partition unmatched issues."""
    matched_issue_indices: set[int] = set()
    entries: list[ManifestMatch] = []

    for raw_entry in manifest:
        defect_id = str(raw_entry["defect_id"])
        category = str(raw_entry["category"])
        expected_rule_id = str(raw_entry["expected_rule_id"])
        expected_severity = str(raw_entry["expected_severity"])
        detection_stage = str(raw_entry["detection_stage"])
        expected_records = tuple(
            sorted(
                set(raw_entry.get("records", []))
                | set(raw_entry.get("expected_missing", []))
            )
        )

        if detection_stage != "static":
            entries.append(
                ManifestMatch(
                    defect_id=defect_id,
                    category=category,
                    expected_rule_id=expected_rule_id,
                    expected_severity=expected_severity,
                    detection_stage=detection_stage,
                    expected_records=expected_records,
                    status="DEFERRED",
                    detected=None,
                    correctly_classified=None,
                    matched_issues=(),
                )
            )
            continue

        expected_set = set(expected_records)
        matching_indices = [
            idx
            for idx, issue in enumerate(issues)
            if issue.rule_id == expected_rule_id
            and expected_set.issubset(set(issue.records))
        ]
        matched_issue_indices.update(matching_indices)
        matched = tuple(issues[idx] for idx in matching_indices)
        detected = bool(matched)
        correctly_classified = detected and any(
            issue.severity.value == expected_severity for issue in matched
        )
        status = (
            "DETECTED"
            if correctly_classified
            else ("SEVERITY_MISMATCH" if detected else "MISSED")
        )
        entries.append(
            ManifestMatch(
                defect_id=defect_id,
                category=category,
                expected_rule_id=expected_rule_id,
                expected_severity=expected_severity,
                detection_stage=detection_stage,
                expected_records=expected_records,
                status=status,
                detected=detected,
                correctly_classified=correctly_classified,
                matched_issues=matched,
            )
        )

    unmatched = [
        issue for idx, issue in enumerate(issues) if idx not in matched_issue_indices
    ]
    collateral = tuple(
        issue for issue in unmatched if set(issue.records) & fixture_ids
    )
    false_positives = tuple(
        issue for issue in unmatched if not (set(issue.records) & fixture_ids)
    )

    return ValidationScorecard(
        as_of=as_of,
        clean_snapshot_hash=clean_snapshot_hash,
        defect_snapshot_hash=defect_snapshot_hash,
        clean_issues=tuple(clean_issues),
        defect_issues=tuple(issues),
        entries=tuple(entries),
        collateral_issues=collateral,
        false_positives=false_positives,
    )


def evaluate_validation(
    *,
    as_of: date = DEFAULT_AS_OF,
    manifest_path: Path = MANIFEST_PATH,
    config_path: Path = DEFAULT_CONFIG_PATH,
    apply_errata: bool = True,
) -> ValidationScorecard:
    """Run static validation on clean and defect databases and score against manifest."""
    manifest = load_manifest(manifest_path, apply_errata=apply_errata)
    fixture_ids = load_fixture_record_ids(manifest=manifest)
    config = load_validation_config(config_path)

    with clean_seed_graph() as (clean_snapshot, clean_graph):
        clean_issues = run_validation(
            RuleContext(
                snapshot=clean_snapshot,
                graph=clean_graph,
                as_of=as_of,
                config=config,
            )
        )
        clean_hash = clean_snapshot.snapshot_hash

    with defect_seed_graph() as (defect_snapshot, defect_graph):
        defect_issues = run_validation(
            RuleContext(
                snapshot=defect_snapshot,
                graph=defect_graph,
                as_of=as_of,
                config=config,
            )
        )
        defect_hash = defect_snapshot.snapshot_hash

    return score_issues(
        defect_issues,
        manifest,
        fixture_ids,
        as_of=as_of,
        clean_snapshot_hash=clean_hash,
        defect_snapshot_hash=defect_hash,
        clean_issues=clean_issues,
    )


def format_scorecard_markdown(
    scorecard: ValidationScorecard,
    *,
    original_scorecard: ValidationScorecard | None = None,
) -> str:
    """Render the validation scorecard as a Markdown report."""
    static_total = len(scorecard.static_entries)
    runtime_total = len(scorecard.runtime_entries)
    lines = [
        "# Validation Defect Manifest Scorecard",
        "",
        f"- Analysis date: `{scorecard.as_of.isoformat()}`",
        f"- Clean snapshot hash: `{scorecard.clean_snapshot_hash}`",
        f"- Defect snapshot hash: `{scorecard.defect_snapshot_hash}`",
        f"- Clean-seed issues: `{len(scorecard.clean_issues)}`",
    ]
    if original_scorecard is not None:
        orig_total = len(original_scorecard.static_entries)
        lines.extend(
            [
                (
                    f"- Original manifest static defects detected: "
                    f"`{original_scorecard.static_detected_count} / {orig_total}` "
                    "(D-05 misses `BOM-907` per `docs/label_errata.md`)"
                ),
                (
                    f"- Errata-corrected static defects detected: "
                    f"`{scorecard.static_detected_count} / {static_total}`"
                ),
            ]
        )
    else:
        lines.append(
            f"- Static defects detected: `{scorecard.static_detected_count} / {static_total}`"
        )
    lines.extend(
        [
            (
                f"- Static defects correctly classified (rule + severity): "
                f"`{scorecard.static_classified_count} / {static_total}`"
            ),
            f"- Runtime defects deferred to Week 4 (C-09): `{runtime_total}`",
            f"- Collateral findings inside fixture region: `{len(scorecard.collateral_issues)}`",
            f"- False positives outside fixture region: `{len(scorecard.false_positives)}`",
            "",
            "## Manifest Results",
            "",
            "| Defect | Category | Stage | Expected Rule | Expected Severity | Status | Matched Records |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for entry in scorecard.entries:
        if entry.detection_stage != "static":
            matched_text = "deferred to Week 4 runtime authorization"
        elif entry.matched_issues:
            matched_text = "; ".join(
                f"{issue.severity.value}: {', '.join(issue.records)}"
                for issue in entry.matched_issues
            )
        else:
            matched_text = (
                f"expected {', '.join(entry.expected_records)} (not matched)"
            )
        lines.append(
            f"| {entry.defect_id} | {entry.category} | {entry.detection_stage} | "
            f"`{entry.expected_rule_id}` | {entry.expected_severity} | "
            f"{entry.status} | {matched_text} |"
        )

    lines.extend(["", "## Collateral Findings Inside Fixture Region", ""])
    if scorecard.collateral_issues:
        for issue in scorecard.collateral_issues:
            lines.append(
                f"- `{issue.rule_id}` ({issue.severity.value}): "
                f"{', '.join(issue.records)} — {issue.message}"
            )
    else:
        lines.append("None.")

    lines.extend(["", "## False Positives Outside Fixture Region", ""])
    if scorecard.false_positives:
        for issue in scorecard.false_positives:
            lines.append(
                f"- `{issue.rule_id}` ({issue.severity.value}): "
                f"{', '.join(issue.records)} — {issue.message}"
            )
    else:
        lines.append("None.")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=DEFAULT_AS_OF,
        help="analysis date in YYYY-MM-DD format (default: 2026-06-01)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="path to write the Markdown scorecard",
    )
    args = parser.parse_args()
    original_scorecard = evaluate_validation(as_of=args.as_of, apply_errata=False)
    corrected_scorecard = evaluate_validation(as_of=args.as_of, apply_errata=True)
    markdown = format_scorecard_markdown(
        corrected_scorecard, original_scorecard=original_scorecard
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown, encoding="utf-8")
    print(markdown, end="")


if __name__ == "__main__":
    main()
