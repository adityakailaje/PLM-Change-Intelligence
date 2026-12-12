from __future__ import annotations

from conftest import AS_OF
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.graph_engine.builder import build_graph
from app.plm.mock_adapter import MockPLMAdapter
from app.validation.engine import (
    Issue,
    RuleContext,
    Severity,
    load_validation_config,
    run_validation,
)
from scripts.score_validation import (
    load_fixture_record_ids,
    load_manifest,
    score_issues,
)


def _run_on_db(database_path) -> tuple[str, list[Issue]]:
    engine = create_sqlite_engine(database_path)
    try:
        adapter = MockPLMAdapter(sessionmaker(bind=engine, expire_on_commit=False))
        snapshot = adapter.get_snapshot()
        graph, _ = build_graph(snapshot)
        context = RuleContext(
            snapshot=snapshot,
            graph=graph,
            as_of=AS_OF,
            config=load_validation_config(),
        )
        return snapshot.snapshot_hash, run_validation(context)
    finally:
        engine.dispose()


def test_defect_manifest_detects_all_static_defects_with_errata(
    clean_database_path, defect_database_path
) -> None:
    clean_hash, clean_issues = _run_on_db(clean_database_path)
    defect_hash, defect_issues = _run_on_db(defect_database_path)

    assert clean_issues == []

    original_manifest = load_manifest(apply_errata=False)
    corrected_manifest = load_manifest(apply_errata=True)
    fixture_ids = load_fixture_record_ids(manifest=corrected_manifest)

    original_scorecard = score_issues(
        defect_issues,
        original_manifest,
        fixture_ids,
        as_of=AS_OF,
        clean_snapshot_hash=clean_hash,
        defect_snapshot_hash=defect_hash,
        clean_issues=clean_issues,
    )
    corrected_scorecard = score_issues(
        defect_issues,
        corrected_manifest,
        fixture_ids,
        as_of=AS_OF,
        clean_snapshot_hash=clean_hash,
        defect_snapshot_hash=defect_hash,
        clean_issues=clean_issues,
    )

    assert original_scorecard.static_detected_count == 7
    missed_original = [
        entry for entry in original_scorecard.static_entries if not entry.detected
    ]
    assert [entry.defect_id for entry in missed_original] == ["D-05"]

    assert corrected_scorecard.static_detected_count == 8
    assert corrected_scorecard.static_classified_count == 8
    assert [entry.defect_id for entry in corrected_scorecard.runtime_entries] == ["D-09"]
    assert corrected_scorecard.runtime_entries[0].status == "DEFERRED"
    assert corrected_scorecard.collateral_issues == ()
    assert corrected_scorecard.false_positives == ()


def test_score_issues_distinguishes_collateral_false_positives_and_severity_mismatch() -> None:
    manifest = [
        {
            "defect_id": "D-01",
            "category": "MISSING_BOM_CHILD",
            "expected_rule_id": "BOM-MISSING-CHILD",
            "records": ["BOM-900", "PART-GHOST-999"],
            "expected_missing": ["PART-GHOST-999"],
            "expected_severity": "BLOCK",
            "detection_stage": "static",
        },
        {
            "defect_id": "D-09",
            "category": "UNAUTHORIZED_APPROVAL",
            "expected_rule_id": "AUTH-DENIED",
            "records": ["u_viewer"],
            "expected_missing": [],
            "expected_severity": "REJECT",
            "detection_stage": "runtime",
        },
    ]
    issues = [
        Issue(
            rule_id="BOM-MISSING-CHILD",
            severity=Severity.WARN,
            records=("BOM-900", "PART-GHOST-999"),
            message="severity mismatch",
        ),
        Issue(
            rule_id="BOM-DUPLICATE",
            severity=Severity.WARN,
            records=("FIX-BRKT-001.A",),
            message="collateral inside fixture",
        ),
        Issue(
            rule_id="EFF-OVERLAP",
            severity=Severity.BLOCK,
            records=("GBX-HSG-001.A", "GBX-HSG-001.B"),
            message="false positive outside fixture",
        ),
    ]
    fixture_ids = frozenset({"BOM-900", "PART-GHOST-999", "FIX-BRKT-001.A"})

    scorecard = score_issues(
        issues,
        manifest,
        fixture_ids,
        as_of=AS_OF,
        clean_snapshot_hash="0" * 64,
        defect_snapshot_hash="1" * 64,
        clean_issues=[],
    )

    assert scorecard.static_detected_count == 1
    assert scorecard.static_classified_count == 0
    assert scorecard.entries[0].status == "SEVERITY_MISMATCH"
    assert scorecard.entries[1].status == "DEFERRED"
    assert [issue.rule_id for issue in scorecard.collateral_issues] == ["BOM-DUPLICATE"]
    assert [issue.rule_id for issue in scorecard.false_positives] == ["EFF-OVERLAP"]
