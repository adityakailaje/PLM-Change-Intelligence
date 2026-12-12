from __future__ import annotations

from conftest import AS_OF
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.graph_engine.builder import build_graph
from app.graph_engine.impact import analyse_change
from app.graph_engine.policy import load_impact_policy
from app.plm.mock_adapter import MockPLMAdapter
from app.schemas.impact import ChangeInput
from app.validation.engine import (
    Issue,
    RuleContext,
    Severity,
    load_validation_config,
    run_validation,
)
from app.validation.readiness import readiness, scope_from_impact
from scripts.scenario_inputs import load_scenario_input


def _load_db_state(database_path):
    engine = create_sqlite_engine(database_path)
    try:
        adapter = MockPLMAdapter(sessionmaker(bind=engine, expire_on_commit=False))
        snapshot = adapter.get_snapshot()
        graph, _ = build_graph(snapshot)
        return snapshot, graph
    finally:
        engine.dispose()


def test_change_inside_defect_fixture_is_blocked_tc06(defect_database_path) -> None:
    snapshot, graph = _load_db_state(defect_database_path)
    policy = load_impact_policy()
    change = ChangeInput(
        ecr_id="ECR-905",
        target_item_revision_id="SA-FIX-A-900.A",
        change_type="dimension_change",
        current_value="10 mm",
        proposed_value="12 mm",
    )
    impact_report = analyse_change(snapshot, graph, policy, change, AS_OF)
    issues = run_validation(
        RuleContext(
            snapshot=snapshot,
            graph=graph,
            as_of=AS_OF,
            config=load_validation_config(),
        )
    )

    scope = scope_from_impact(
        impact_report, target_id=change.target_item_revision_id
    )
    verdict = readiness(issues, scope)

    assert verdict.blocked is True
    assert verdict.ready is False
    assert "BOM-CYCLE" in {issue.rule_id for issue in verdict.blocking_issues}


def test_ecr_024_on_defect_database_is_not_blocked_f08_isolation(
    defect_database_path,
) -> None:
    snapshot, graph = _load_db_state(defect_database_path)
    policy = load_impact_policy()
    change = load_scenario_input("ECR-024", snapshot, AS_OF)
    impact_report = analyse_change(snapshot, graph, policy, change, AS_OF)
    issues = run_validation(
        RuleContext(
            snapshot=snapshot,
            graph=graph,
            as_of=AS_OF,
            config=load_validation_config(),
        )
    )

    assert len(issues) == 8
    scope = scope_from_impact(
        impact_report, target_id=change.target_item_revision_id
    )
    verdict = readiness(issues, scope)

    assert verdict.blocked is False
    assert verdict.ready is True
    assert verdict.blocking_issues == ()
    assert verdict.warning_issues == ()


def test_readiness_allows_warnings_and_infos_without_blocking() -> None:
    issues = [
        Issue(
            rule_id="REV-DOC-MISMATCH",
            severity=Severity.WARN,
            records=("PART-001.A", "REL-001"),
            message="warn in scope",
        ),
        Issue(
            rule_id="BOM-CYCLE",
            severity=Severity.BLOCK,
            records=("OTHER-900.A",),
            message="block outside scope",
        ),
    ]

    verdict = readiness(issues, {"PART-001.A"})

    assert verdict.ready is True
    assert verdict.blocked is False
    assert verdict.blocking_issues == ()
    assert [issue.rule_id for issue in verdict.warning_issues] == [
        "REV-DOC-MISMATCH"
    ]
