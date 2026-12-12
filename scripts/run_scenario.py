"""Run deterministic impact analysis for one documented ECR scenario."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from app.graph_engine.impact import analyse_change
from app.graph_engine.policy import DEFAULT_POLICY_PATH, load_impact_policy
from app.validation.engine import RuleContext, load_validation_config, run_validation
from app.validation.readiness import readiness
from scripts.impact_runtime import clean_seed_graph
from scripts.scenario_inputs import load_scenario_input

DEFAULT_AS_OF = date(2026, 6, 1)


def run_scenario(
    scenario_id: str,
    *,
    as_of: date = DEFAULT_AS_OF,
    policy_path: Path = DEFAULT_POLICY_PATH,
) -> dict[str, object]:
    with clean_seed_graph() as (snapshot, graph):
        change = load_scenario_input(scenario_id, snapshot, as_of)
        policy = load_impact_policy(policy_path)
        report = analyse_change(snapshot, graph, policy, change, as_of)
        config = load_validation_config()
        issues = run_validation(
            RuleContext(snapshot=snapshot, graph=graph, as_of=as_of, config=config)
        )
        verdict = readiness(
            issues, report, target_id=change.target_item_revision_id
        )
        return {
            "impact": report.model_dump(mode="json"),
            "validation_issues": [
                {
                    "rule_id": issue.rule_id,
                    "severity": issue.severity.value,
                    "records": list(issue.records),
                    "message": issue.message,
                }
                for issue in issues
            ],
            "readiness": {
                "ready": verdict.ready,
                "blocked": verdict.blocked,
                "blocking_rules": [issue.rule_id for issue in verdict.blocking_issues],
            },
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ecr_id", help="scenario ID, for example ECR-024")
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=DEFAULT_AS_OF,
        help="analysis date in YYYY-MM-DD format (default: 2026-06-01)",
    )
    args = parser.parse_args()
    result = run_scenario(args.ecr_id, as_of=args.as_of)
    impact = result["impact"]
    verdict = result["readiness"]
    findings = impact["findings"]
    print(f"Scenario: {args.ecr_id}  |  As of: {args.as_of}")
    print(f"Target: {impact['findings'][0]['target_id'] if impact['findings'] else 'no findings'}")
    print(f"Impact findings: {len(findings)}")
    for finding in findings:
        print(
            f"  - {finding['target_id']} [{finding['link_basis']}] "
            f"{finding['rationale']}"
        )
    print(f"Static validation issues: {len(result['validation_issues'])}")
    print(
        "Readiness: "
        + ("READY" if verdict["ready"] else "BLOCKED")
        + (
            f" ({', '.join(verdict['blocking_rules'])})"
            if verdict["blocking_rules"]
            else ""
        )
    )


if __name__ == "__main__":
    main()
