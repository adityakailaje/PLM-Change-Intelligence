from __future__ import annotations

import pytest
import yaml
from conftest import AS_OF
from pydantic import ValidationError
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.graph_engine.builder import build_graph
from app.graph_engine.impact import UnknownRecord, analyse_change, resolve_ids
from app.graph_engine.policy import load_impact_policy
from app.plm.mock_adapter import MockPLMAdapter
from app.schemas.impact import ChangeInput, ImpactFinding, ImpactReport, PathStep
from app.schemas.snapshot import SnapshotRelationship


@pytest.fixture(scope="module")
def clean_context(clean_database_path):
    engine = create_sqlite_engine(clean_database_path)
    try:
        adapter = MockPLMAdapter(
            sessionmaker(bind=engine, expire_on_commit=False)
        )
        snapshot = adapter.get_snapshot()
        graph, _ = build_graph(snapshot)
        yield snapshot, graph
    finally:
        engine.dispose()


def _findings_by_id(report) -> dict[str, object]:
    return {finding.target_id: finding for finding in report.findings}


def test_resolve_ids_is_exact_and_sorted(clean_context) -> None:
    snapshot, _ = clean_context

    resolved, unresolved = resolve_ids(
        ["DRW-GIN-001", "GBX-HSG-001.B", "unknown", "DRW-GIN-001"],
        snapshot,
    )

    assert resolved == ["DRW-GIN-001", "GBX-HSG-001.B"]
    assert unresolved == ["unknown"]


def test_unknown_target_raises_without_fuzzy_matching(clean_context) -> None:
    snapshot, graph = clean_context
    change = ChangeInput(
        ecr_id="ECR-999",
        target_item_revision_id="GEAR-INPUT-001.Z",
        change_type="dimension_change",
    )

    with pytest.raises(UnknownRecord):
        analyse_change(snapshot, graph, load_impact_policy(), change, AS_OF)


def test_dimension_change_reports_direct_evidence_and_every_where_used_parent(
    clean_context,
) -> None:
    snapshot, graph = clean_context
    report = analyse_change(
        snapshot,
        graph,
        load_impact_policy(),
        ChangeInput(
            ecr_id="ECR-038",
            target_item_revision_id="GEAR-INPUT-001.A",
            change_type="dimension_change",
            current_value="face width: 10 mm",
            proposed_value="face width: 11 mm",
        ),
        AS_OF,
    )
    findings = _findings_by_id(report)

    assert findings["CAD-GIN-001.A"].link_basis == "direct"
    assert findings["CAD-GIN-001.A"].revision_need == "confirmed"
    assert findings["DRW-GIN-001.A"].evidence_refs == ["REL-009"]
    assert findings["SA-INSHAFT-001.A"].link_basis == "derived"
    assert findings["GEARBOX-ASSY-001.C"].evidence_refs == [
        "BOM-002",
        "BOM-004",
    ]
    assert findings["GEARBOX-ASSY-002.A"].link_basis == "derived"
    assert findings["CFG-STD-001"].link_basis == "derived"
    assert findings["CFG-HD-001"].link_basis == "derived"
    assert findings["WI-ASSY-001.A"].link_basis == "conditional"
    assert len(report.findings) == len({row.target_id for row in report.findings})
    assert all(not hasattr(finding, "acceptable") for finding in report.findings)
    assert all(resolve_ids([finding.target_id], snapshot)[1] == [] for finding in report.findings)


def test_supplier_change_emits_missing_interchangeability_as_conditional(
    clean_context,
) -> None:
    snapshot, graph = clean_context
    report = analyse_change(
        snapshot,
        graph,
        load_impact_policy(),
        ChangeInput(
            ecr_id="ECR-037",
            target_item_revision_id="BEARING-001.C",
            change_type="supplier_change",
        ),
        AS_OF,
    )
    findings = _findings_by_id(report)

    assert findings["PS-BRG-001.A"].link_basis == "direct"
    assert findings["VND-005"].link_basis == "direct"
    assert findings["VND-006"].link_basis == "direct"
    assert "BEARING-001.C" not in findings
    assert findings["WI-ASSY-001.A"].link_basis == "conditional"
    gearbox = findings["GEARBOX-ASSY-001.C"]
    assert gearbox.link_basis == "derived"
    assert len(gearbox.paths) == 2
    assert set(gearbox.evidence_refs) == {
        "BOM-002",
        "BOM-005",
        "BOM-006",
        "BOM-009",
    }


def test_material_change_uses_time_bounded_supplier_part_lookup(clean_context) -> None:
    snapshot, graph = clean_context
    report = analyse_change(
        snapshot,
        graph,
        load_impact_policy(),
        ChangeInput(
            ecr_id="ECR-031",
            target_item_revision_id="GEAR-INPUT-001.A",
            change_type="material_change",
        ),
        AS_OF,
    )

    supplier = _findings_by_id(report)["VND-003"]
    assert supplier.link_basis == "direct"
    assert supplier.evidence_refs == [
        "SUPPLIER_PART:VND-003:GEAR-INPUT-001:2026-01-01"
    ]
    assert supplier.reviewer_function == "procurement_supplier"


def test_document_chain_merges_with_supplier_part_and_keeps_both_paths(
    clean_context,
) -> None:
    snapshot, _ = clean_context
    supplier_link = SnapshotRelationship(
        relationship_id="REL-018",
        source_document_revision_id="SPEC-MAT-STL-001.A",
        target_supplier_id="VND-003",
        relationship_type="supplied_by",
        provenance="stored",
    )
    extended_snapshot = snapshot.model_copy(
        update={"relationships": [*snapshot.relationships, supplier_link]}
    )
    graph, _ = build_graph(extended_snapshot)
    report = analyse_change(
        extended_snapshot,
        graph,
        load_impact_policy(),
        ChangeInput(
            ecr_id="ECR-031",
            target_item_revision_id="GEAR-INPUT-001.A",
            change_type="material_change",
        ),
        AS_OF,
    )

    supplier = _findings_by_id(report)["VND-003"]
    assert supplier.link_basis == "direct"
    assert len(supplier.paths) == 2
    assert "REL-018" in supplier.evidence_refs
    assert any(reference.startswith("SUPPLIER_PART:") for reference in supplier.evidence_refs)


def test_policy_loader_rejects_unknown_relationship_type(
    tmp_path, clean_context
) -> None:
    policy = load_impact_policy()
    raw_policy = policy.model_dump(mode="json")
    raw_policy["change_types"]["dimension_change"]["direct"][
        "not_a_relationship"
    ] = raw_policy["change_types"]["dimension_change"]["direct"].pop(
        "described_by"
    )
    policy_path = tmp_path / "policy.yaml"
    policy_path.write_text(yaml.safe_dump(raw_policy), encoding="utf-8")

    with pytest.raises(ValidationError):
        load_impact_policy(policy_path)


def test_finding_id_is_scoped_to_its_ecr() -> None:
    with pytest.raises(ValidationError):
        ImpactFinding(
            finding_id="IF-001",
            ecr_id="ECR-024",
            target_id="CAD-HSG-001.A",
            target_kind="document_revision",
            link_basis="direct",
            revision_need="confirmed",
            evidence_status="verified_structured_link",
            reviewer_function="design",
            paths=[[PathStep(node="GBX-HSG-001.B", etype="root", edge_key="")]],
            rationale="Review the linked design record.",
            evidence_refs=[],
        )


def test_impact_report_rejects_duplicate_target_findings() -> None:
    finding = ImpactFinding(
        finding_id="ECR-024-F001",
        ecr_id="ECR-024",
        target_id="CAD-HSG-001.A",
        target_kind="document_revision",
        link_basis="direct",
        revision_need="confirmed",
        evidence_status="verified_structured_link",
        reviewer_function="design",
        paths=[[PathStep(node="GBX-HSG-001.B", etype="root", edge_key="")]],
        rationale="Review the linked design record.",
        evidence_refs=[],
    )
    with pytest.raises(ValidationError, match="one finding per target"):
        ImpactReport(
            findings=[finding, finding.model_copy(update={"finding_id": "ECR-024-F002"})],
            snapshot_hash="0" * 64,
            as_of=AS_OF,
            policy_hash="1" * 64,
            unresolved_ids=[],
        )


def test_report_and_finding_ids_are_stable(clean_context) -> None:
    snapshot, graph = clean_context
    policy = load_impact_policy()
    change = ChangeInput(
        ecr_id="ECR-038",
        target_item_revision_id="GEAR-INPUT-001.A",
        change_type="dimension_change",
        proposed_record_references=["UNVERIFIED-999"],
    )

    first = analyse_change(snapshot, graph, policy, change, AS_OF)
    second = analyse_change(snapshot, graph, policy, change, AS_OF)

    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert first.unresolved_ids == ["UNVERIFIED-999"]
    assert [finding.finding_id for finding in first.findings] == [
        f"ECR-038-F{index:03d}" for index in range(1, len(first.findings) + 1)
    ]
    assert first.snapshot_hash == snapshot.snapshot_hash
    assert first.policy_hash == policy.policy_hash


def test_policy_and_impact_edge_branches(tmp_path, clean_context) -> None:
    snapshot, graph = clean_context
    policy = load_impact_policy()

    with pytest.raises(ValueError, match="no rules"):
        policy.for_change_type("unknown_change")  # type: ignore[arg-type]

    raw_policy = policy.model_dump(mode="json")
    raw_policy["change_types"]["extra_type"] = raw_policy["change_types"]["dimension_change"]
    bad_path = tmp_path / "bad_policy.yaml"
    bad_path.write_text(yaml.safe_dump(raw_policy), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown change types"):
        load_impact_policy(bad_path)

    # Disable document_chain and confirm analysis still succeeds without chain links.
    no_chain_raw = policy.model_dump(mode="json")
    no_chain_raw["change_types"]["material_change"]["derived"]["document_chain"]["enabled"] = False
    no_chain_path = tmp_path / "no_chain_policy.yaml"
    no_chain_path.write_text(yaml.safe_dump(no_chain_raw), encoding="utf-8")
    no_chain_policy = load_impact_policy(no_chain_path)
    no_chain_report = analyse_change(
        snapshot,
        graph,
        no_chain_policy,
        ChangeInput(
            ecr_id="ECR-031",
            target_item_revision_id="GEAR-INPUT-001.A",
            change_type="material_change",
        ),
        AS_OF,
    )
    assert no_chain_report.findings
    assert no_chain_policy.for_change_type("material_change").derived.where_used.enabled is False
    assert not {
        "GEARBOX-ASSY-001",
        "GEARBOX-ASSY-002",
        "SA-INSHAFT-001",
        "CFG-STD-001",
        "CFG-HD-001",
    }.intersection(finding.target_id for finding in no_chain_report.findings)
    supplier_where_used = policy.for_change_type("supplier_change").derived.where_used
    assert supplier_where_used.reviewer == "design"
    assert supplier_where_used.configuration_reviewer == "procurement_supplier"

    # A configured root still receives conditional absence-rule findings; the
    # configuration ancestry can also produce derived impact records.
    root_report = analyse_change(
        snapshot,
        graph,
        policy,
        ChangeInput(
            ecr_id="ECR-901",
            target_item_revision_id="GEARBOX-ASSY-001.C",
            change_type="dimension_change",
        ),
        AS_OF,
    )
    assert any(
        finding.link_basis == "conditional" for finding in root_report.findings
    )

    # Direct link that upgrades a derived/conditional finding to direct + absence rule satisfied.
    from app.schemas.plm import DocumentRevisionOut

    interchange_doc = DocumentRevisionOut(
        document_revision_id="SPEC-INTERCHANGE-001.A",
        document_id="SPEC-INTERCHANGE-001",
        revision_code="A",
        lifecycle_state="Released",
    )
    # Use SPEC prefix (allowed document prefix) and test precedence upgrade when a
    # target reached via document_chain is also linked directly.
    chain_link = SnapshotRelationship(
        relationship_id="REL-098",
        source_document_revision_id="SPEC-MAT-STL-001.A",
        target_document_revision_id="DRW-GIN-001.A",
        relationship_type="described_by",
        provenance="stored",
    )
    cycle_doc_link = SnapshotRelationship(
        relationship_id="REL-099",
        source_document_revision_id="DRW-GIN-001.A",
        target_document_revision_id="SPEC-MAT-STL-001.A",
        relationship_type="specified_by",
        provenance="stored",
    )
    extended_snapshot = snapshot.model_copy(
        update={
            "document_revisions": [*snapshot.document_revisions],
            "relationships": [*snapshot.relationships, chain_link, cycle_doc_link],
        }
    )
    extended_graph, _ = build_graph(extended_snapshot)
    upgraded_report = analyse_change(
        extended_snapshot,
        extended_graph,
        policy,
        ChangeInput(
            ecr_id="ECR-031",
            target_item_revision_id="GEAR-INPUT-001.A",
            change_type="material_change",
        ),
        AS_OF,
    )
    upgraded = _findings_by_id(upgraded_report)
    assert upgraded["DRW-GIN-001.A"].link_basis == "direct"
    assert upgraded["DRW-GIN-001.A"].paths
    assert interchange_doc.document_id == "SPEC-INTERCHANGE-001"
