import csv
import json
import re
from collections import Counter
from pathlib import Path

import networkx as nx
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.graph_engine.builder import build_graph, to_mermaid
from app.plm.mock_adapter import MockPLMAdapter
from app.schemas.plm import RECORD_ID_PATTERNS

ROOT = Path(__file__).resolve().parents[1]
DEFECT_DIR = ROOT / "data" / "seed" / "defects"


def _read_snapshot(database_path):
    engine = create_sqlite_engine(database_path)
    try:
        return MockPLMAdapter(
            sessionmaker(bind=engine, expire_on_commit=False)
        ).get_snapshot()
    finally:
        engine.dispose()


def _sorted_edges(graph: nx.MultiDiGraph) -> list[tuple[str, str, str, str, str]]:
    return sorted(
        (
            source,
            target,
            key,
            attributes["etype"],
            attributes["provenance"],
        )
        for source, target, key, attributes in graph.edges(keys=True, data=True)
    )


def test_clean_snapshot_builds_all_nodes_and_bom_edges(clean_database_path) -> None:
    snapshot = _read_snapshot(clean_database_path)
    graph, item_index = build_graph(snapshot)
    node_counts = Counter(attributes["kind"] for _, attributes in graph.nodes(data=True))

    assert node_counts == {
        "item_revision": len(snapshot.item_revisions),
        "document_revision": len(snapshot.document_revisions),
        "supplier": len(snapshot.suppliers),
        "configuration": len(snapshot.configurations),
    }
    contains = [
        (source, target, key)
        for source, target, key, attributes in graph.edges(keys=True, data=True)
        if attributes["etype"] == "contains"
    ]
    assert len(contains) == len(snapshot.bom_lines)
    assert {key for _, _, key in contains} == {
        line.bom_line_id for line in snapshot.bom_lines
    }
    assert all(
        "etype" in attributes and "provenance" in attributes
        for _, _, _, attributes in graph.edges(keys=True, data=True)
    )
    assert item_index["GBX-HSG-001"] == ["GBX-HSG-001.A", "GBX-HSG-001.B"]


def test_defect_snapshot_preserves_missing_and_parallel_bom_edges(
    defect_database_path,
) -> None:
    snapshot = _read_snapshot(defect_database_path)
    graph, _ = build_graph(snapshot)

    assert graph.nodes["PART-GHOST-999"] == {"kind": "unknown", "exists": False}
    parallel = graph.get_edge_data(
        "GEARBOX-ASSY-900.A", "FIX-BRKT-001.A"
    )
    assert parallel is not None
    assert set(parallel) == {"BOM-905", "BOM-906"}


def test_snapshot_hash_and_graph_edges_are_deterministic(clean_database_path) -> None:
    first_snapshot = _read_snapshot(clean_database_path)
    second_snapshot = _read_snapshot(clean_database_path)
    first_graph, _ = build_graph(first_snapshot)
    second_graph, _ = build_graph(second_snapshot)

    assert first_snapshot.snapshot_hash == second_snapshot.snapshot_hash
    assert first_snapshot.snapshot_hash == first_snapshot.model_copy(
        update={
            "bom_lines": list(reversed(first_snapshot.bom_lines)),
            "relationships": list(reversed(first_snapshot.relationships)),
        }
    ).snapshot_hash
    assert _sorted_edges(first_graph) == _sorted_edges(second_graph)


def test_mermaid_neighborhood_is_deterministic(clean_database_path) -> None:
    graph, _ = build_graph(_read_snapshot(clean_database_path))

    first = to_mermaid(graph, "GBX-HSG-001.B", depth=2)

    assert first == to_mermaid(graph, "GBX-HSG-001.B", depth=2)
    assert first.startswith("flowchart LR\n")
    assert "contains" in first


def test_mermaid_renders_placeholder_nodes_and_validates_inputs(
    defect_graph,
) -> None:
    import pytest

    rendered = to_mermaid(defect_graph, "GEARBOX-ASSY-900.A", depth=1)

    assert "PART-GHOST-999" in rendered
    assert "classDef missing" in rendered

    with pytest.raises(KeyError):
        to_mermaid(defect_graph, "NO-SUCH-NODE.A", depth=1)

    with pytest.raises(ValueError, match="depth"):
        to_mermaid(defect_graph, "GEARBOX-ASSY-900.A", depth=-1)


def test_defect_fixture_record_ids_match_registered_id_patterns() -> None:
    patterns = tuple(RECORD_ID_PATTERNS.values())
    fixture_ids: set[str] = set()
    for path in DEFECT_DIR.glob("*.csv"):
        with path.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                fixture_ids.update(
                    value
                    for field, value in row.items()
                    if field.endswith("_id") and value
                )
    manifest = json.loads((ROOT / "data" / "seed" / "defect_manifest.json").read_text())
    for entry in manifest:
        fixture_ids.update(entry["records"])
        fixture_ids.update(entry["expected_missing"])

    assert fixture_ids
    assert all(
        any(re.fullmatch(pattern, record_id) for pattern in patterns)
        for record_id in fixture_ids
    )
