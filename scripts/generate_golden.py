"""Generate canonical JSON golden reports for the three primary ECR scenarios."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from app.graph_engine.impact import analyse_change
from app.graph_engine.policy import DEFAULT_POLICY_PATH, load_impact_policy
from scripts.impact_runtime import clean_seed_graph
from scripts.scenario_inputs import load_scenario_input

DEFAULT_AS_OF = date(2026, 6, 1)
DEFAULT_SCENARIOS = ("ECR-024", "ECR-031", "ECR-037")
DEFAULT_GOLDEN_DIR = Path("tests/golden")


def canonical_report_json(report_dict: dict[str, object]) -> str:
    """Serialize a report dict deterministically with sorted keys."""
    return json.dumps(report_dict, sort_keys=True, indent=2) + "\n"


def generate_golden(
    scenarios: tuple[str, ...] = DEFAULT_SCENARIOS,
    *,
    as_of: date = DEFAULT_AS_OF,
    policy_path: Path = DEFAULT_POLICY_PATH,
    output_dir: Path = DEFAULT_GOLDEN_DIR,
) -> list[Path]:
    """Write canonical JSON golden reports for the given scenarios."""
    policy = load_impact_policy(policy_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with clean_seed_graph() as (snapshot, graph):
        for ecr_id in scenarios:
            change = load_scenario_input(ecr_id, snapshot, as_of)
            report = analyse_change(snapshot, graph, policy, change, as_of)
            target_path = output_dir / f"{ecr_id}.json"
            target_path.write_text(
                canonical_report_json(report.model_dump(mode="json")),
                encoding="utf-8",
            )
            written.append(target_path)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=DEFAULT_AS_OF,
        help="analysis date in YYYY-MM-DD format (default: 2026-06-01)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_GOLDEN_DIR,
        help="directory for golden JSON files",
    )
    args = parser.parse_args()
    for path in generate_golden(as_of=args.as_of, output_dir=args.output_dir):
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
