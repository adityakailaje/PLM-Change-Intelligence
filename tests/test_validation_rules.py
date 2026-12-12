from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
import yaml
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.graph_engine.builder import build_graph
from app.plm.mock_adapter import MockPLMAdapter
from app.schemas.plm import DocumentRevisionOut, ItemRevisionOut
from app.schemas.snapshot import PLMSnapshot, SnapshotBOMLine, SnapshotRelationship
from app.validation.engine import (
    RULES,
    Issue,
    LifecycleSets,
    RuleContext,
    RuleOptions,
    Severity,
    ValidationConfig,
    load_validation_config,
    run_validation,
)

AS_OF = date(2026, 6, 1)


def _item_revision(
    item_id: str,
    *,
    revision: str = "A",
    lifecycle: str = "Released",
) -> ItemRevisionOut:
    return ItemRevisionOut(
        item_revision_id=f"{item_id}.{revision}",
        item_id=item_id,
        revision_code=revision,
        lifecycle_state=lifecycle,
        created_at=datetime(2025, 1, 1, tzinfo=UTC),
        released_at=datetime(2025, 2, 1, tzinfo=UTC)
        if lifecycle == "Released"
        else None,
    )


def _document_revision(
    document_id: str, *, revision: str = "A"
) -> DocumentRevisionOut:
    return DocumentRevisionOut(
        document_revision_id=f"{document_id}.{revision}",
        document_id=document_id,
        revision_code=revision,
        lifecycle_state="Released",
    )


def _bom_line(
    bom_line_id: str,
    parent: str,
    child: str,
    *,
    quantity: Decimal | None = Decimal(1),
    find_number: str | None = "10",
) -> SnapshotBOMLine:
    values = {
        "bom_line_id": bom_line_id,
        "parent_item_revision_id": parent,
        "child_item_revision_id": child,
        "quantity": quantity,
        "find_number": find_number,
    }
    if quantity is None:
        return SnapshotBOMLine.model_construct(**values)
    return SnapshotBOMLine(**values)


def _snapshot(
    *,
    item_revisions: list[ItemRevisionOut] | None = None,
    document_revisions: list[DocumentRevisionOut] | None = None,
    bom_lines: list[SnapshotBOMLine] | None = None,
    relationships: list[SnapshotRelationship] | None = None,
) -> PLMSnapshot:
    return PLMSnapshot(
        item_revisions=item_revisions or [],
        document_revisions=document_revisions or [],
        bom_lines=bom_lines or [],
        relationships=relationships or [],
        suppliers=[],
        supplier_parts=[],
        configurations=[],
    )


def _context(snapshot: PLMSnapshot, *, config: ValidationConfig | None = None) -> RuleContext:
    graph, _ = build_graph(snapshot)
    return RuleContext(
        snapshot=snapshot,
        graph=graph,
        as_of=AS_OF,
        config=config or ValidationConfig(),
    )


def _load_snapshot(database_path) -> PLMSnapshot:
    engine = create_sqlite_engine(database_path)
    try:
        adapter = MockPLMAdapter(
            sessionmaker(bind=engine, expire_on_commit=False)
        )
        return adapter.get_snapshot()
    finally:
        engine.dispose()


def test_validation_config_registers_five_structural_rules() -> None:
    config = load_validation_config()

    assert set(RULES) == {
        "BOM-MISSING-CHILD",
        "BOM-QTY-INVALID",
        "BOM-DUPLICATE",
        "BOM-CYCLE",
        "REF-DANGLING",
    }
    assert set(config.rules) == set(RULES)
    assert config.lifecycle_sets == LifecycleSets()


def test_validation_config_rejects_unknown_rules(tmp_path) -> None:
    path = tmp_path / "validation_rules.yaml"
    path.write_text(
        yaml.safe_dump({"rules": {"MADE-UP": {"enabled": True}}}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unknown validation rule IDs"):
        load_validation_config(path)


def test_validation_config_loads_severity_override(tmp_path) -> None:
    path = tmp_path / "validation_rules.yaml"
    path.write_text(
        yaml.safe_dump(
            {"rules": {"BOM-DUPLICATE": {"enabled": True, "severity": "INFO"}}}
        ),
        encoding="utf-8",
    )

    config = load_validation_config(path)

    assert config.rules["BOM-DUPLICATE"].severity == Severity.INFO


def test_bom_missing_child_reports_unresolved_endpoint() -> None:
    parent = _item_revision("ASSEMBLY-001")
    valid_child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, valid_child],
        bom_lines=[
            _bom_line("BOM-001", parent.item_revision_id, "PART-GHOST-999")
        ],
    )

    issues = run_validation(_context(snapshot), enabled={"BOM-MISSING-CHILD"})

    assert len(issues) == 1
    assert issues[0].rule_id == "BOM-MISSING-CHILD"
    assert issues[0].severity == Severity.BLOCK
    assert issues[0].records == (
        "BOM-001",
        "PART-GHOST-999",
    )
    assert issues[0].details["unresolved_id"] == "PART-GHOST-999"


def test_bom_missing_child_ignores_existing_endpoints() -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line(
                "BOM-001", parent.item_revision_id, child.item_revision_id
            )
        ],
    )

    assert run_validation(_context(snapshot), enabled={"BOM-MISSING-CHILD"}) == []


def test_bom_missing_parent_reports_unresolved_endpoint() -> None:
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[child],
        bom_lines=[
            _bom_line(
                "BOM-001", "ASSEMBLY-GHOST-999.A", child.item_revision_id
            )
        ],
    )

    issues = run_validation(_context(snapshot), enabled={"BOM-MISSING-CHILD"})

    assert len(issues) == 1
    assert issues[0].records == ("ASSEMBLY-GHOST-999.A", "BOM-001")
    assert issues[0].details["endpoint"] == "parent"


@pytest.mark.parametrize("quantity", [Decimal(0), Decimal(-1), None])
def test_bom_quantity_rejects_null_zero_and_negative(quantity) -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line(
                "BOM-001",
                parent.item_revision_id,
                child.item_revision_id,
                quantity=quantity,
            )
        ],
    )

    issues = run_validation(_context(snapshot), enabled={"BOM-QTY-INVALID"})

    assert len(issues) == 1
    assert issues[0].severity == Severity.BLOCK
    assert "BOM-001" in issues[0].records


def test_bom_quantity_accepts_positive_value() -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line(
                "BOM-001",
                parent.item_revision_id,
                child.item_revision_id,
                quantity=Decimal("0.001"),
            )
        ],
    )

    assert run_validation(_context(snapshot), enabled={"BOM-QTY-INVALID"}) == []


def test_bom_duplicate_requires_identical_find_number() -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    base = (parent.item_revision_id, child.item_revision_id)
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line("BOM-001", *base, find_number="10"),
            _bom_line("BOM-002", *base, find_number="10"),
            _bom_line("BOM-003", *base, find_number="20"),
        ],
    )

    issues = run_validation(_context(snapshot), enabled={"BOM-DUPLICATE"})

    assert len(issues) == 1
    assert issues[0].severity == Severity.WARN
    assert issues[0].details["bom_line_ids"] == ["BOM-001", "BOM-002"]


def test_bom_duplicate_ignores_distinct_find_numbers() -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line("BOM-001", parent.item_revision_id, child.item_revision_id, find_number="10"),
            _bom_line("BOM-002", parent.item_revision_id, child.item_revision_id, find_number="20"),
        ],
    )

    assert run_validation(_context(snapshot), enabled={"BOM-DUPLICATE"}) == []


@pytest.mark.parametrize(
    "edges",
    [
        [("ASSEMBLY-001.A", "PART-VALID-001.A", "BOM-001"),
         ("PART-VALID-001.A", "ASSEMBLY-001.A", "BOM-002")],
        [("ASSEMBLY-001.A", "ASSEMBLY-001.A", "BOM-001")],
    ],
)
def test_bom_cycle_reports_multi_node_and_self_cycles(edges) -> None:
    revisions = [
        _item_revision("ASSEMBLY-001"),
        _item_revision("PART-VALID-001"),
    ]
    snapshot = _snapshot(
        item_revisions=revisions,
        bom_lines=[
            _bom_line(line_id, parent, child)
            for parent, child, line_id in edges
        ],
    )

    issues = run_validation(_context(snapshot), enabled={"BOM-CYCLE"})

    assert len(issues) == 1
    assert issues[0].severity == Severity.BLOCK
    assert set(issues[0].details["bom_line_ids"]) == {
        edge[2] for edge in edges
    }


def test_bom_cycle_ignores_acyclic_structure() -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line(
                "BOM-001", parent.item_revision_id, child.item_revision_id
            )
        ],
    )

    assert run_validation(_context(snapshot), enabled={"BOM-CYCLE"}) == []


def _relationship(target_document_revision_id: str) -> SnapshotRelationship:
    return SnapshotRelationship(
        relationship_id="REL-001",
        source_item_revision_id="PART-VALID-001.A",
        target_document_revision_id=target_document_revision_id,
        relationship_type="described_by",
        provenance="stored",
    )


def test_ref_dangling_reports_unresolved_relationship_endpoint() -> None:
    source = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[source],
        relationships=[_relationship("CAD-PART-001.A")],
    )

    issues = run_validation(_context(snapshot), enabled={"REF-DANGLING"})

    assert len(issues) == 1
    assert issues[0].severity == Severity.BLOCK
    assert issues[0].records == ("CAD-PART-001.A", "REL-001")
    assert issues[0].details["unresolved_id"] == "CAD-PART-001.A"


def test_ref_dangling_accepts_existing_typed_endpoints() -> None:
    source = _item_revision("PART-VALID-001")
    document = _document_revision("CAD-PART-001")
    snapshot = _snapshot(
        item_revisions=[source],
        document_revisions=[document],
        relationships=[_relationship(document.document_revision_id)],
    )

    assert run_validation(_context(snapshot), enabled={"REF-DANGLING"}) == []


def test_configured_severity_override_and_enabled_filter() -> None:
    parent = _item_revision("ASSEMBLY-001")
    child = _item_revision("PART-VALID-001")
    snapshot = _snapshot(
        item_revisions=[parent, child],
        bom_lines=[
            _bom_line("BOM-001", parent.item_revision_id, "PART-GHOST-999"),
            _bom_line(
                "BOM-002", parent.item_revision_id, parent.item_revision_id
            ),
        ],
    )
    config = ValidationConfig(
        rules={
            "BOM-MISSING-CHILD": RuleOptions(
                enabled=True, severity=Severity.WARN
            ),
            "BOM-CYCLE": RuleOptions(enabled=False),
        }
    )

    issues = run_validation(
        _context(snapshot, config=config),
        enabled={"BOM-MISSING-CHILD", "BOM-CYCLE"},
    )

    assert len(issues) == 1
    assert issues[0].severity == Severity.WARN


def test_run_validation_rejects_unknown_rule_selection() -> None:
    snapshot = _snapshot()

    with pytest.raises(ValueError, match="unknown enabled validation rule IDs"):
        run_validation(_context(snapshot), enabled={"UNKNOWN"})


def test_clean_seed_has_no_enabled_static_validation_issues(clean_database_path) -> None:
    snapshot = _load_snapshot(clean_database_path)
    graph, _ = build_graph(snapshot)
    context = RuleContext(
        snapshot=snapshot,
        graph=graph,
        as_of=AS_OF,
        config=load_validation_config(),
    )

    assert run_validation(context) == []


def test_defect_fixture_reports_expected_structural_defects(
    defect_database_path,
) -> None:
    snapshot = _load_snapshot(defect_database_path)
    graph, _ = build_graph(snapshot)
    context = RuleContext(
        snapshot=snapshot,
        graph=graph,
        as_of=AS_OF,
        config=load_validation_config(),
    )

    issues = run_validation(context)
    issues_by_rule: dict[str, list[Issue]] = {}
    for issue in issues:
        issues_by_rule.setdefault(issue.rule_id, []).append(issue)

    assert set(issues_by_rule) == {
        "BOM-MISSING-CHILD",
        "BOM-QTY-INVALID",
        "BOM-DUPLICATE",
        "BOM-CYCLE",
    }
    missing_child = issues_by_rule["BOM-MISSING-CHILD"]
    assert len(missing_child) == 1
    assert "PART-GHOST-999" in missing_child[0].records
    assert any("BOM-904" in issue.records for issue in issues_by_rule["BOM-QTY-INVALID"])
    assert any(
        {"BOM-905", "BOM-906"}.issubset(issue.records)
        for issue in issues_by_rule["BOM-DUPLICATE"]
    )
    assert any(
        {"SA-FIX-A-900.A", "SA-FIX-B-900.A"}.issubset(issue.records)
        for issue in issues_by_rule["BOM-CYCLE"]
    )
    assert all(
        issue.severity == Severity.BLOCK
        for rule_id in (
            "BOM-MISSING-CHILD",
            "BOM-QTY-INVALID",
            "BOM-CYCLE",
        )
        for issue in issues_by_rule[rule_id]
    )
    assert all(
        issue.severity == Severity.WARN
        for issue in issues_by_rule["BOM-DUPLICATE"]
    )
