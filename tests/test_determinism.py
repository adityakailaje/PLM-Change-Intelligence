from __future__ import annotations

import json
from pathlib import Path

import networkx as nx
import pytest
from conftest import AS_OF

try:
    from hypothesis import given, settings
    from hypothesis import strategies as st
except ImportError:  # Hypothesis is optional for the Week 2 suite.
    given = settings = st = None

from app.graph_engine.impact import analyse_change
from app.graph_engine.policy import load_impact_policy
from app.graph_engine.traversal import bom_cycles
from app.validation.engine import (
    RuleContext,
    load_validation_config,
    run_validation,
)
from scripts.generate_golden import canonical_report_json
from scripts.scenario_inputs import load_scenario_input

GOLDEN_DIR = Path(__file__).resolve().parent / "golden"


def _canonical_json(payload: object) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def _serialize_issues(issues) -> list[dict[str, object]]:
    return [
        {
            "rule_id": issue.rule_id,
            "severity": issue.severity.value,
            "records": list(issue.records),
            "message": issue.message,
            "details": issue.details,
        }
        for issue in issues
    ]


@pytest.mark.parametrize("ecr_id", ["ECR-024", "ECR-031", "ECR-037", "ECR-038"])
def test_impact_engine_is_byte_identical_across_runs(
    clean_snapshot, clean_graph, ecr_id: str
) -> None:
    policy = load_impact_policy()
    change = load_scenario_input(ecr_id, clean_snapshot, AS_OF)

    first = analyse_change(clean_snapshot, clean_graph, policy, change, AS_OF)
    second = analyse_change(clean_snapshot, clean_graph, policy, change, AS_OF)

    assert first.snapshot_hash == second.snapshot_hash == clean_snapshot.snapshot_hash
    assert first.policy_hash == second.policy_hash == policy.policy_hash
    assert _canonical_json(first.model_dump(mode="json")) == _canonical_json(
        second.model_dump(mode="json")
    )


def test_validation_engine_is_byte_identical_across_runs(
    clean_snapshot, clean_graph, defect_snapshot, defect_graph
) -> None:
    config = load_validation_config()

    for snapshot, graph in (
        (clean_snapshot, clean_graph),
        (defect_snapshot, defect_graph),
    ):
        first = run_validation(
            RuleContext(snapshot=snapshot, graph=graph, as_of=AS_OF, config=config)
        )
        second = run_validation(
            RuleContext(snapshot=snapshot, graph=graph, as_of=AS_OF, config=config)
        )
        assert _canonical_json(_serialize_issues(first)) == _canonical_json(
            _serialize_issues(second)
        )


@pytest.mark.parametrize("ecr_id", ["ECR-024", "ECR-031", "ECR-037"])
def test_primary_scenarios_match_golden_regression_files(
    clean_snapshot, clean_graph, ecr_id: str
) -> None:
    policy = load_impact_policy()
    change = load_scenario_input(ecr_id, clean_snapshot, AS_OF)
    report = analyse_change(clean_snapshot, clean_graph, policy, change, AS_OF)

    actual = canonical_report_json(report.model_dump(mode="json"))
    golden_path = GOLDEN_DIR / f"{ecr_id}.json"
    expected = golden_path.read_text(encoding="utf-8")

    assert actual == expected


if st is not None:
    @st.composite
    def _random_dag_with_back_edge(draw):
        node_count = draw(st.integers(min_value=2, max_value=12))
        nodes = [f"N-{index:02d}" for index in range(node_count)]
        dag = nx.MultiDiGraph()
        for node in nodes:
            dag.add_node(node, kind="item_revision", exists=True)
        edge_counter = 0
        for i in range(node_count):
            for j in range(i + 1, node_count):
                if draw(st.booleans()):
                    edge_counter += 1
                    dag.add_edge(nodes[i], nodes[j], key=f"BOM-{edge_counter:03d}", etype="contains")
        reachable_pairs = [
            (u, v) for i, u in enumerate(nodes) for v in nodes[i + 1:]
            if nx.has_path(dag, u, v)
        ]
        if reachable_pairs:
            u, v = draw(st.sampled_from(reachable_pairs))
        else:
            u, v = nodes[0], nodes[1]
            edge_counter += 1
            dag.add_edge(u, v, key=f"BOM-{edge_counter:03d}", etype="contains")
        return dag, (v, u, f"BOM-{edge_counter + 1:03d}")


if st is not None:
    @settings(max_examples=40, deadline=None)
    @given(_random_dag_with_back_edge())
    def test_random_dags_never_report_cycles_and_single_back_edge_reports_one_component(
        dag_and_back_edge,
    ) -> None:
        dag, (src, dst, edge_key) = dag_and_back_edge
        assert bom_cycles(dag) == []
        cyclic = dag.copy()
        cyclic.add_edge(src, dst, key=edge_key, etype="contains")
        cycles = bom_cycles(cyclic)
        assert len(cycles) == 1
        assert {src, dst}.issubset(cycles[0].members)
