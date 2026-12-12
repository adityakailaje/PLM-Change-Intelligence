from datetime import date
from decimal import Decimal

import networkx as nx
import pytest
from conftest import AS_OF
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.graph_engine.builder import build_graph
from app.graph_engine.traversal import (
    bom_cycles,
    explode,
    format_path,
    rollup_quantities,
    where_used,
)
from app.plm.mock_adapter import BOMCycleError, MockPLMAdapter


def _read_graph(database_path) -> nx.MultiDiGraph:
    engine = create_sqlite_engine(database_path)
    try:
        adapter = MockPLMAdapter(sessionmaker(bind=engine, expire_on_commit=False))
        graph, _ = build_graph(adapter.get_snapshot())
        return graph
    finally:
        engine.dispose()


def test_housing_where_used_has_two_gearboxes_and_two_configurations(
    clean_database_path,
) -> None:
    graph = _read_graph(clean_database_path)

    paths, ancestors = where_used(graph, "GBX-HSG-001.B", as_of=AS_OF)

    assert len(paths) == 2
    assert ancestors == [
        "CFG-HD-001",
        "CFG-STD-001",
        "GEARBOX-ASSY-001.C",
        "GEARBOX-ASSY-002.A",
    ]
    assert format_path("GBX-HSG-001.B", paths[0]) == (
        "GBX-HSG-001.B <-[contains:BOM-001]- GEARBOX-ASSY-001.C "
        "<-[has_top_item:TOP:CFG-STD-001]- CFG-STD-001"
    )


def test_bearing_where_used_keeps_four_paths_and_six_distinct_ancestors(
    clean_database_path,
) -> None:
    graph = _read_graph(clean_database_path)

    paths, ancestors = where_used(graph, "BEARING-001.C", as_of=AS_OF)

    assert len(paths) == 4
    assert ancestors == [
        "CFG-HD-001",
        "CFG-STD-001",
        "GEARBOX-ASSY-001.C",
        "GEARBOX-ASSY-002.A",
        "SA-INSHAFT-001.A",
        "SA-OUTSHAFT-001.A",
    ]


def test_where_used_obeys_inclusive_start_and_exclusive_bom_end(
    clean_database_path,
) -> None:
    graph = _read_graph(clean_database_path)
    graph["GEARBOX-ASSY-001.C"]["GBX-HSG-001.B"]["BOM-001"]["eff"] = (
        date(2026, 6, 1),
        date(2026, 7, 1),
    )

    start_paths, start_ancestors = where_used(
        graph, "GBX-HSG-001.B", as_of=date(2026, 6, 1)
    )
    end_paths, end_ancestors = where_used(
        graph, "GBX-HSG-001.B", as_of=date(2026, 7, 1)
    )

    assert len(start_paths) == 2
    assert "GEARBOX-ASSY-001.C" in start_ancestors
    assert len(end_paths) == 1
    assert "GEARBOX-ASSY-001.C" not in end_ancestors


def test_bearing_quantity_rollup_is_four_per_standard_gearbox(
    clean_database_path,
) -> None:
    graph = _read_graph(clean_database_path)

    result = explode(graph, "GEARBOX-ASSY-001.C", as_of=AS_OF)

    assert rollup_quantities(result.rows)["BEARING-001.C"] == Decimal(4)
    assert not result.cycles
    assert not result.truncated


def test_old_housing_revision_has_no_clean_seed_parents(clean_database_path) -> None:
    graph = _read_graph(clean_database_path)

    paths, ancestors = where_used(graph, "GBX-HSG-001.A", as_of=AS_OF)

    assert paths == []
    assert ancestors == []


def test_include_superseded_enables_audit_parent_paths() -> None:
    graph = nx.MultiDiGraph()
    graph.add_node(
        "GBX-HSG-001.A",
        kind="item_revision",
        lifecycle="Superseded",
        eff=(date(2024, 1, 1), date(2026, 1, 1)),
        exists=True,
    )
    graph.add_node(
        "GEARBOX-ASSY-001.C",
        kind="item_revision",
        lifecycle="Superseded",
        eff=(date(2024, 1, 1), date(2026, 1, 1)),
        exists=True,
    )
    graph.add_edge(
        "GEARBOX-ASSY-001.C",
        "GBX-HSG-001.A",
        key="BOM-001",
        etype="contains",
        provenance="stored",
        quantity=Decimal(1),
        eff=(None, None),
    )

    default_paths, _ = where_used(
        graph, "GBX-HSG-001.A", as_of=date(2025, 1, 1)
    )
    audit_paths, audit_ancestors = where_used(
        graph,
        "GBX-HSG-001.A",
        as_of=date(2025, 1, 1),
        include_superseded=True,
    )

    assert default_paths == []
    assert len(audit_paths) == 1
    assert audit_ancestors == ["GEARBOX-ASSY-001.C"]


def test_depth_and_path_caps_truncate_results(clean_database_path) -> None:
    graph = _read_graph(clean_database_path)

    shallow = explode(graph, "GEARBOX-ASSY-001.C", as_of=AS_OF, max_depth=1)
    bounded_paths, _ = where_used(
        graph, "BEARING-001.C", as_of=AS_OF, max_depth=1
    )
    limited_paths, _ = where_used(
        graph, "BEARING-001.C", as_of=AS_OF, max_paths=1
    )

    assert shallow.truncated
    assert all(row.level == 1 for row in shallow.rows)
    assert len(bounded_paths) == 2
    assert len(limited_paths) == 1


def test_defect_bom_cycle_is_data_and_matches_adapter_cycle(
    defect_database_path,
) -> None:
    graph = _read_graph(defect_database_path)
    cycles = bom_cycles(graph)

    assert len(cycles) == 1
    assert cycles[0].members == ("SA-FIX-A-900.A", "SA-FIX-B-900.A")
    assert set(cycles[0].example[:-1]) == set(cycles[0].members)

    engine = create_sqlite_engine(defect_database_path)
    try:
        adapter = MockPLMAdapter(sessionmaker(bind=engine, expire_on_commit=False))
        with pytest.raises(BOMCycleError) as error:
            adapter.get_bom("GEARBOX-ASSY-900.A", levels=None, as_of=AS_OF)
    finally:
        engine.dispose()

    assert set(error.value.cycle_path[:-1]) == set(cycles[0].members)
    explosion = explode(graph, "GEARBOX-ASSY-900.A", as_of=AS_OF)
    assert explosion.cycles
    assert set(explosion.cycles[0].path[:-1]) == set(cycles[0].members)


def test_clean_bom_has_no_cycles(clean_database_path) -> None:
    assert bom_cycles(_read_graph(clean_database_path)) == []


def test_traversal_validates_roots_bounds_and_inactive_configurations(
    clean_graph,
) -> None:
    with pytest.raises(KeyError):
        explode(clean_graph, "MISSING-NODE.A", as_of=AS_OF)
    with pytest.raises(ValueError, match="max_depth"):
        explode(clean_graph, "GEARBOX-ASSY-001.C", as_of=AS_OF, max_depth=0)
    with pytest.raises(ValueError, match="max_paths"):
        explode(clean_graph, "GEARBOX-ASSY-001.C", as_of=AS_OF, max_paths=0)

    capped = explode(clean_graph, "GEARBOX-ASSY-001.C", as_of=AS_OF, max_paths=2)
    assert capped.truncated is True
    assert len(capped.rows) == 2

    with pytest.raises(KeyError):
        where_used(clean_graph, "MISSING-NODE.A", as_of=AS_OF)
    with pytest.raises(ValueError, match="max_depth"):
        where_used(clean_graph, "GBX-HSG-001.B", as_of=AS_OF, max_depth=0)
    with pytest.raises(ValueError, match="max_paths"):
        where_used(clean_graph, "GBX-HSG-001.B", as_of=AS_OF, max_paths=0)

    graph = nx.MultiDiGraph()
    graph.add_node(
        "TOP-001.A",
        kind="item_revision",
        lifecycle="Superseded",
        eff=(date(2024, 1, 1), date(2025, 1, 1)),
        exists=True,
    )
    graph.add_node("CFG-OLD-001", kind="configuration", exists=True)
    graph.add_edge(
        "CFG-OLD-001",
        "TOP-001.A",
        key="TOP:CFG-OLD-001",
        etype="has_top_item",
        eff=(date(2024, 1, 1), date(2025, 1, 1)),
    )
    graph.add_node("CFG-EXP-001", kind="configuration", exists=True)
    graph.add_edge(
        "CFG-EXP-001",
        "TOP-001.A",
        key="TOP:CFG-EXP-001",
        etype="has_top_item",
        eff=(date(2026, 1, 1), None),
    )

    assert where_used(graph, "TOP-001.A", as_of=AS_OF) == ([], [])

    cycle_graph = nx.MultiDiGraph()
    for node in ("A.A", "B.A", "C.A", "D.A"):
        cycle_graph.add_node(node, kind="item_revision", exists=True)
    cycle_graph.add_edge("A.A", "B.A", key="BOM-1", etype="contains")
    cycle_graph.add_edge("B.A", "D.A", key="BOM-2", etype="contains")
    cycle_graph.add_edge("B.A", "C.A", key="BOM-3", etype="contains")
    cycle_graph.add_edge("C.A", "A.A", key="BOM-4", etype="contains")
    cycle_graph.add_edge("D.A", "C.A", key="BOM-5", etype="contains")
    cycles = bom_cycles(cycle_graph)
    assert len(cycles) == 1
    assert cycles[0].members == ("A.A", "B.A", "C.A", "D.A")
