"""Score deterministic impact reports against frozen scenario labels."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from statistics import mean
from typing import Any, Literal

from app.graph_engine.impact import analyse_change
from app.graph_engine.policy import DEFAULT_POLICY_PATH, load_impact_policy
from scripts.impact_runtime import clean_seed_graph
from scripts.scenario_inputs import load_scenario_input

DEFAULT_AS_OF = date(2026, 6, 1)
LABEL_DIRECTORY = Path("data/change_scenarios/expected_impacts")
ORIGINAL_LABEL_OVERRIDES = {
    "ECR-037": Path("docs/evidence/week2/label_versions/original/ECR-037.json")
}


def base_id(record_id: str) -> str:
    """Normalize revision-level IDs to the record IDs used by the labels."""
    return record_id.rsplit(".", 1)[0]


def prf(expected: set[str], found: set[str]) -> dict[str, int | float | None]:
    tp = len(expected & found)
    fp = len(found - expected)
    fn = len(expected - found)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
    }


def score(label: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    expected = {
        row["record_id"]: row["link_basis"] for row in label["expected"]
    }
    found: dict[str, dict[str, Any]] = {}
    for finding in report["findings"]:
        record_id = base_id(finding["target_id"])
        current = found.get(record_id)
        if current is None or _basis_rank(finding["link_basis"]) > _basis_rank(
            current["link_basis"]
        ):
            found[record_id] = finding
    expected_confirmed = {
        record_id
        for record_id, basis in expected.items()
        if basis in {"direct", "derived"}
    }
    found_confirmed = {
        record_id
        for record_id, finding in found.items()
        if finding["link_basis"] in {"direct", "derived"}
    }
    expected_conditional = {
        record_id for record_id, basis in expected.items() if basis == "conditional"
    }
    found_conditional = {
        record_id
        for record_id, finding in found.items()
        if finding["link_basis"] == "conditional"
    }

    true_positives = sorted(set(expected) & set(found))
    expected_by_id = {row["record_id"]: row for row in label["expected"]}
    agreements: dict[str, dict[str, int | float | None]] = {}
    for attribute in ("link_basis", "revision_need", "reviewer_function"):
        matching = sum(
            expected_by_id[record_id][attribute]
            == found[record_id][attribute]
            for record_id in true_positives
        )
        agreements[attribute] = {
            "matching": matching,
            "total": len(true_positives),
            "agreement": matching / len(true_positives) if true_positives else None,
        }

    return {
        "all": prf(set(expected), set(found)),
        "confirmed": prf(expected_confirmed, found_confirmed),
        "conditional": prf(expected_conditional, found_conditional),
        "attribute_agreement": agreements,
        "expected_ids": sorted(expected),
        "found_ids": sorted(found),
        "_expected": expected,
        "_found": found,
    }


def _basis_rank(value: str) -> int:
    return {"conditional": 0, "derived": 1, "direct": 2}[value]


def _load_label(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as label_file:
        label = json.load(label_file)
    if not isinstance(label, dict) or not isinstance(label.get("expected"), list):
        raise TypeError(f"invalid impact label file: {path}")
    return label


def _label_path(path: Path, label_version: Literal["original", "corrected"]) -> Path:
    if label_version == "original":
        return ORIGINAL_LABEL_OVERRIDES.get(path.stem, path)
    return path


def _scorecard_markdown(
    rows: list[tuple[str, dict[str, Any]]],
    *,
    as_of: date,
    snapshot_hash: str,
    policy_hash: str,
    label_version: Literal["original", "corrected"],
) -> str:
    output = [
        (
            "# Raw Impact Scorecard"
            if label_version == "original"
            else "# Impact Scorecard Against Corrected Labels"
        ),
        "",
        (
            f"These scores use the {label_version} labels and configured policy. "
            "Record IDs are normalized to their base IDs. `n/a` means the ratio "
            "denominator is zero, not perfect performance."
        ),
        "",
        f"- Analysis date: `{as_of.isoformat()}`",
        f"- Label set: `{label_version}`",
        f"- Snapshot hash: `{snapshot_hash}`",
        f"- Policy hash: `{policy_hash}`",
        "",
        "| Scenario | Scope | TP | FP | FN | Precision | Recall |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for scenario_id, metrics in rows:
        for scope in ("all", "confirmed", "conditional"):
            result = metrics[scope]
            precision = (
                "n/a" if result["precision"] is None else f"{result['precision']:.3f}"
            )
            recall = (
                "n/a" if result["recall"] is None else f"{result['recall']:.3f}"
            )
            output.append(
                f"| {scenario_id} | {scope} | {result['tp']} | {result['fp']} | "
                f"{result['fn']} | {precision} | {recall} |"
            )

    output.extend(
        [
            "",
            "## Pooled and Per-Scenario Mean",
            "",
            "| Scope | Pooled TP | Pooled FP | Pooled FN | Pooled Precision | Pooled Recall | Mean Scenario Precision | Mean Scenario Recall |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for scope in ("all", "confirmed", "conditional"):
        pooled_expected: set[str] = set()
        pooled_found: set[str] = set()
        for scenario_id, metrics in rows:
            for record_id, basis in metrics["_expected"].items():
                if scope == "all" or (
                    scope == "confirmed" and basis in {"direct", "derived"}
                ) or (scope == "conditional" and basis == "conditional"):
                    pooled_expected.add(f"{scenario_id}:{record_id}")
            for record_id, finding in metrics["_found"].items():
                basis = finding["link_basis"]
                if scope == "all" or (
                    scope == "confirmed" and basis in {"direct", "derived"}
                ) or (scope == "conditional" and basis == "conditional"):
                    pooled_found.add(f"{scenario_id}:{record_id}")
        pooled_metrics = prf(pooled_expected, pooled_found)
        mean_precision = [
            metrics[scope]["precision"]
            for _, metrics in rows
            if metrics[scope]["precision"] is not None
        ]
        mean_recall = [
            metrics[scope]["recall"]
            for _, metrics in rows
            if metrics[scope]["recall"] is not None
        ]
        mean_precision_text = (
            f"{mean(mean_precision):.3f}" if mean_precision else "n/a"
        )
        mean_recall_text = f"{mean(mean_recall):.3f}" if mean_recall else "n/a"
        pooled_precision = (
            "n/a"
            if pooled_metrics["precision"] is None
            else f"{pooled_metrics['precision']:.3f}"
        )
        pooled_recall = (
            "n/a"
            if pooled_metrics["recall"] is None
            else f"{pooled_metrics['recall']:.3f}"
        )
        output.append(
            f"| {scope} | {pooled_metrics['tp']} | {pooled_metrics['fp']} | "
            f"{pooled_metrics['fn']} | {pooled_precision} | {pooled_recall} | "
            f"{mean_precision_text} | {mean_recall_text} |"
        )
    output.extend(["", "## Attribute Agreement on True Positives", ""])
    for scenario_id, metrics in rows:
        output.append(f"### {scenario_id}")
        output.append("")
        for attribute, result in metrics["attribute_agreement"].items():
            rate = result["agreement"]
            output.append(
                f"- {attribute}: {result['matching']}/{result['total']} "
                f"({('n/a' if rate is None else f'{rate:.3f}')})"
            )
        output.append("")
    output.extend(["## Record-Level Differences", ""])
    for scenario_id, metrics in rows:
        expected_ids = set(metrics["_expected"])
        found_ids = set(metrics["_found"])
        output.append(f"### {scenario_id}")
        output.append("")
        output.append(
            f"- False negatives: {', '.join(sorted(expected_ids - found_ids)) or 'none'}"
        )
        output.append(
            f"- False positives: {', '.join(sorted(found_ids - expected_ids)) or 'none'}"
        )
        output.append("")
    if label_version == "original":
        output.append(
            "This is the original-label raw baseline. Any later correction must be recorded in `docs/label_errata.md` and scored separately."
        )
    else:
        output.append(
            "This corrected-label comparison uses the checked-in impact policy. Read it alongside the original-label raw baseline; ECR-038 was held out from policy changes."
        )
    return "\n".join(output) + "\n"


def calculate_scorecard(
    *,
    as_of: date = DEFAULT_AS_OF,
    policy_path: Path = DEFAULT_POLICY_PATH,
    label_version: Literal["original", "corrected"] = "original",
) -> str:
    labels = sorted(LABEL_DIRECTORY.glob("ECR-*.json"))
    if not labels:
        raise FileNotFoundError(f"no impact labels found under {LABEL_DIRECTORY}")
    policy = load_impact_policy(policy_path)
    scored: list[tuple[str, dict[str, Any]]] = []
    with clean_seed_graph() as (snapshot, graph):
        for label_path in labels:
            label_path = _label_path(label_path, label_version)
            label = _load_label(label_path)
            scenario_id = str(label["ecr_id"])
            change = load_scenario_input(scenario_id, snapshot, as_of)
            report = analyse_change(snapshot, graph, policy, change, as_of)
            scored.append((scenario_id, score(label, report.model_dump(mode="json"))))
        snapshot_hash = snapshot.snapshot_hash
    return _scorecard_markdown(
        scored,
        as_of=as_of,
        snapshot_hash=snapshot_hash,
        policy_hash=policy.policy_hash,
        label_version=label_version,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=DEFAULT_AS_OF,
        help="analysis date in YYYY-MM-DD format (default: 2026-06-01)",
    )
    parser.add_argument(
        "--label-version",
        choices=("original", "corrected"),
        default="original",
        help="score against the frozen original labels or current corrected labels",
    )
    parser.add_argument(
        "--policy-path",
        type=Path,
        default=DEFAULT_POLICY_PATH,
        help="policy YAML path (use the archived baseline policy to reproduce raw scores)",
    )
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/week2/impact_scorecard_raw.md"))
    args = parser.parse_args()
    report = calculate_scorecard(
        as_of=args.as_of,
        label_version=args.label_version,
        policy_path=args.policy_path,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
