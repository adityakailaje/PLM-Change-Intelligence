from __future__ import annotations

from datetime import date

import pytest
from conftest import AS_OF
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database.connection import configure_sqlite_connection
from app.database.seed import seed_database
from app.plm.mock_adapter import (
    BOMCycleError,
    BOMReferenceError,
    CurrentRevisionConflictError,
    MockPLMAdapter,
    PLMRecordNotFound,
)


@pytest.fixture
def adapter() -> MockPLMAdapter:
    engine = create_engine("sqlite:///:memory:")
    event.listen(engine, "connect", configure_sqlite_connection)
    seed_database(database_engine=engine)
    yield MockPLMAdapter(sessionmaker(bind=engine, expire_on_commit=False))
    engine.dispose()


def test_get_revision_resolves_as_of_date(adapter: MockPLMAdapter) -> None:
    historical = adapter.get_revision("GBX-HSG-001", as_of=date(2026, 1, 1))
    current = adapter.get_revision("GBX-HSG-001", as_of=AS_OF)
    exact = adapter.get_revision("GBX-HSG-001", revision_code="A", as_of=AS_OF)

    assert historical.item_revision_id == "GBX-HSG-001.B"
    assert current.item_revision_id == "GBX-HSG-001.B"
    assert exact.item_revision_id == "GBX-HSG-001.A"
    assert adapter.get_lifecycle_state("GBX-HSG-001.B") == "Released"


def test_item_and_revision_queries_return_pydantic_models(
    adapter: MockPLMAdapter,
) -> None:
    item = adapter.get_item("GBX-HSG-001")
    revisions = adapter.list_revisions("GBX-HSG-001")

    assert item.item_id == "GBX-HSG-001"
    assert [revision.revision_code for revision in revisions] == ["A", "B"]
    assert all(hasattr(revision, "model_dump") for revision in revisions)


def test_full_bom_explosion_returns_each_effective_line_once(
    adapter: MockPLMAdapter,
) -> None:
    lines = adapter.get_bom("GEARBOX-ASSY-001.C", levels=None, as_of=AS_OF)

    assert len(lines) == 66
    assert {f"BOM-{number:03d}" for number in range(1, 11)} <= {
        line.bom_line_id for line in lines
    }


def test_where_used_returns_expected_direct_parents(adapter: MockPLMAdapter) -> None:
    housing_uses = adapter.get_where_used("GBX-HSG-001", as_of=AS_OF)
    bearing_uses = adapter.get_where_used("BEARING-001", as_of=AS_OF)

    housing = next(
        result for result in housing_uses if result.item_revision_id == "GBX-HSG-001.B"
    )
    assert {parent.item_id for parent in housing.parents} == {
        "GEARBOX-ASSY-001",
        "GEARBOX-ASSY-002",
    }
    bearing = next(
        result for result in bearing_uses if result.item_revision_id == "BEARING-001.C"
    )
    assert {parent.item_id for parent in bearing.parents} == {
        "SA-INSHAFT-001",
        "SA-OUTSHAFT-001",
    }


def test_related_documents_support_relationship_filter(
    adapter: MockPLMAdapter,
) -> None:
    all_documents = adapter.get_related_documents("GBX-HSG-001.B")
    drawings = adapter.get_related_documents(
        "GBX-HSG-001.B", relationship_types=["described_by"]
    )

    assert len(all_documents) == 7
    assert {row.record_id for row in drawings} == {
        "CAD-HSG-001.B",
        "DRW-HSG-001.B",
    }
    assert all(row.record_type == "DocumentRevision" for row in all_documents)


def test_unknown_records_raise_explicit_not_found(adapter: MockPLMAdapter) -> None:
    with pytest.raises(PLMRecordNotFound):
        adapter.get_item("UNKNOWN-999")
    with pytest.raises(PLMRecordNotFound):
        adapter.get_revision("GBX-HSG-001", as_of=date(2020, 1, 1))


def test_change_record_write_is_not_implemented_until_week_three(
    adapter: MockPLMAdapter,
) -> None:
    with pytest.raises(NotImplementedError):
        adapter.create_change_record({})


def test_full_explosion_detects_cycle_before_invalid_reference_output(
    tmp_path,
) -> None:
    from pathlib import Path

    from app.database.defects import load_defects

    database_path = Path(tmp_path) / "adapter-defects.db"
    engine = create_engine(f"sqlite:///{database_path}")
    event.listen(engine, "connect", configure_sqlite_connection)
    try:
        seed_database(database_engine=engine)
    finally:
        engine.dispose()
    load_defects(database_path)

    defect_engine = create_engine(f"sqlite:///{database_path}")
    event.listen(defect_engine, "connect", configure_sqlite_connection)
    try:
        defect_adapter = MockPLMAdapter(sessionmaker(bind=defect_engine))
        with pytest.raises(BOMReferenceError) as reference_error:
            defect_adapter.get_bom(
                "GEARBOX-ASSY-900.A", levels=1, as_of=AS_OF
            )
        assert reference_error.value.missing_revision_ids == ["PART-GHOST-999"]
        with pytest.raises(BOMCycleError) as error:
            defect_adapter.get_bom("GEARBOX-ASSY-900.A", levels=None, as_of=AS_OF)
        assert error.value.cycle_path == [
            "SA-FIX-A-900.A",
            "SA-FIX-B-900.A",
            "SA-FIX-A-900.A",
        ]
        with pytest.raises(CurrentRevisionConflictError):
            defect_adapter.get_revision("FIX-BRKT-001", as_of=date(2024, 7, 1))
    finally:
        defect_engine.dispose()
