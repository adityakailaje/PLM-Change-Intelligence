from __future__ import annotations

import csv
import json
import re
import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import URL, create_engine, event, text

from app.database.connection import configure_sqlite_connection
from app.database.defects import load_defects
from app.database.seed import DEFAULT_SEED_DIR, seed_database
from scripts.generate_filler import generate_filler

ROOT = Path(__file__).resolve().parents[1]
DICTIONARY = ROOT / "docs" / "data_dictionary.md"
EXPECTED_IMPACTS_DIR = ROOT / "data" / "change_scenarios" / "expected_impacts"
DEFECT_DIR = DEFAULT_SEED_DIR / "defects"


def _registry_rows() -> list[tuple[str, str]]:
    in_registry = False
    records: list[tuple[str, str]] = []
    for line in DICTIONARY.read_text(encoding="utf-8").splitlines():
        if line == "## ID Registry":
            in_registry = True
            continue
        if in_registry and line.startswith("#"):
            break
        if not in_registry or not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        id_cell = cells[0].replace("`", "")
        record_type = cells[1]
        if " through " in id_cell:
            start, end = id_cell.split(" through ")
            first = re.fullmatch(r"([A-Z-]+)(\d{3})", start)
            last = re.fullmatch(r"([A-Z-]+)(\d{3})", end)
            assert first is not None and last is not None
            assert first.group(1) == last.group(1)
            records.extend(
                (f"{first.group(1)}{number:03d}", record_type)
                for number in range(int(first.group(2)), int(last.group(2)) + 1)
            )
        else:
            records.append((id_cell, record_type))
    return records


def _resolve_clean_registry_id(connection, record_id: str, record_type: str) -> bool:
    record_type = record_type.lower()
    if "itemrevision" in record_type:
        table, column = "item_revision", "item_revision_id"
    elif "documentrevision" in record_type:
        table, column = "document_revision", "document_revision_id"
    elif "configuration" in record_type and "configurationitem" not in record_type:
        table, column = "product_configuration", "config_id"
    elif "userrole" in record_type:
        table, column = "user_role", "user_id"
    elif record_type == "item":
        table, column = "item", "item_id"
    elif record_type == "document":
        table, column = "document", "document_id"
    elif record_type == "bomline":
        table, column = "bom_line", "bom_line_id"
    elif record_type == "relationship":
        table, column = "relationship", "relationship_id"
    elif record_type == "supplier":
        table, column = "supplier", "supplier_id"
    elif record_type == "ecr":
        table, column = "ecr", "ecr_id"
    elif record_type == "role":
        with (DEFAULT_SEED_DIR / "roles.csv").open(encoding="utf-8") as file:
            role_ids = {row["role_id"] for row in csv.DictReader(file)}
        return record_id in role_ids
    else:
        return False
    return (
        connection.scalar(
            text(f'SELECT count(*) FROM "{table}" WHERE "{column}" = :record_id'),
            {"record_id": record_id},
        )
        == 1
    )


def _record_exists(connection, record_id: str) -> bool:
    columns = (
        ("item", "item_id"),
        ("item_revision", "item_revision_id"),
        ("document", "document_id"),
        ("document_revision", "document_revision_id"),
        ("bom_line", "bom_line_id"),
        ("relationship", "relationship_id"),
        ("supplier", "supplier_id"),
        ("ecr", "ecr_id"),
        ("product_configuration", "config_id"),
        ("user_role", "user_id"),
    )
    return any(
        connection.scalar(
            text(f'SELECT count(*) FROM "{table}" WHERE "{column}" = :record_id'),
            {"record_id": record_id},
        )
        for table, column in columns
    )


def test_clean_seed_has_target_volumes_and_no_fixture_records(sqlite_engine) -> None:
    counts = seed_database(database_engine=sqlite_engine)
    assert counts == seed_database(database_engine=sqlite_engine)
    assert 45 <= counts["item"] <= 55
    assert 90 <= counts["item_revision"] <= 110
    assert counts["bom_line"] >= 70
    assert counts["supplier"] == 8
    assert counts["relationship"] >= 17

    with sqlite_engine.connect() as connection:
        document_counts = dict(
            connection.execute(
                text(
                    "SELECT document_type, count(*) FROM document GROUP BY document_type"
                )
            ).all()
        )
        assert document_counts["CAD"] == 30
        assert document_counts["DRW"] == 30
        assert document_counts["SPEC"] == 15
        assert document_counts["PP"] == 10
        assert document_counts["IP"] == 10
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM item "
                    "WHERE item_id LIKE '%-900' OR item_id LIKE 'FIX-%' OR item_id LIKE 'SA-FIX-%'"
                )
            )
            == 0
        )
        for table, column in (
            ("item_revision", "item_revision_id"),
            ("document", "document_id"),
            ("document_revision", "document_revision_id"),
            ("bom_line", "bom_line_id"),
            ("relationship", "relationship_id"),
        ):
            assert (
                connection.scalar(
                    text(
                        f'SELECT count(*) FROM "{table}" WHERE "{column}" LIKE "%-900%" '
                        f'OR "{column}" LIKE "FIX-%" OR "{column}" LIKE "SA-FIX-%" '
                        f'OR "{column}" LIKE "%-FIX-%"'
                    )
                )
                == 0
            )
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM bom_line b "
                    "LEFT JOIN item_revision p ON p.item_revision_id = b.parent_item_revision_id "
                    "LEFT JOIN item_revision c ON c.item_revision_id = b.child_item_revision_id "
                    "WHERE p.item_revision_id IS NULL OR c.item_revision_id IS NULL"
                )
            )
            == 0
        )
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM relationship r "
                    "LEFT JOIN item_revision i ON i.item_revision_id = r.source_item_revision_id "
                    "LEFT JOIN document_revision sd "
                    "ON sd.document_revision_id = r.source_document_revision_id "
                    "LEFT JOIN document_revision td "
                    "ON td.document_revision_id = r.target_document_revision_id "
                    "LEFT JOIN supplier s ON s.supplier_id = r.target_supplier_id "
                    "WHERE (r.source_item_revision_id IS NOT NULL AND i.item_revision_id IS NULL) "
                    "OR (r.source_document_revision_id IS NOT NULL AND sd.document_revision_id IS NULL) "
                    "OR (r.target_document_revision_id IS NOT NULL AND td.document_revision_id IS NULL) "
                    "OR (r.target_supplier_id IS NOT NULL AND s.supplier_id IS NULL)"
                )
            )
            == 0
        )


def test_every_seeded_record_in_id_registry_resolves(sqlite_engine) -> None:
    seed_database(database_engine=sqlite_engine)
    with sqlite_engine.connect() as connection:
        checked = 0
        for record_id, record_type in _registry_rows():
            lowered_type = record_type.lower()
            if (
                "defect fixture" in lowered_type
                or "expected missing" in lowered_type
                or "source alias" in lowered_type
                or "ecr scenario" in lowered_type
                or "defect identifier" in lowered_type
                or "validation rule" in lowered_type
                or "test case" in lowered_type
                or "acceptance criterion" in lowered_type
                or "requirement" in lowered_type
                or "finding" in lowered_type
                or "plan task" in lowered_type
                or "task identifier" in lowered_type
                or "decision record" in lowered_type
                or "material-grade label" in lowered_type
            ):
                continue
            assert _resolve_clean_registry_id(connection, record_id, record_type), (
                f"{record_id} ({record_type}) is not present in the clean seed"
            )
            checked += 1
        assert checked >= 50


def test_expected_impact_record_ids_resolve_in_clean_seed(sqlite_engine) -> None:
    seed_database(database_engine=sqlite_engine)
    with sqlite_engine.connect() as connection:
        paths = sorted(EXPECTED_IMPACTS_DIR.glob("*.json"))
        assert {path.stem for path in paths} == {
            "ECR-024",
            "ECR-031",
            "ECR-037",
            "ECR-038",
        }
        for path in paths:
            payload = json.loads(path.read_text(encoding="utf-8"))
            assert payload["ecr_id"] == path.stem
            assert _record_exists(connection, payload["target"]), (
                f"{path.name}: target {payload['target']} is not present in the clean seed"
            )
            seen_record_ids: set[str] = set()
            for finding in payload.get("expected", []):
                record_id = finding["record_id"]
                assert record_id not in seen_record_ids, (
                    f"{path.name}: duplicate impact label for {record_id}"
                )
                seen_record_ids.add(record_id)
                assert finding["link_basis"] in {"direct", "derived", "conditional"}
                assert finding["revision_need"] in {"confirmed", "review_required"}
                assert finding["reviewer_function"] in {
                    "design",
                    "manufacturing",
                    "quality",
                    "procurement_supplier",
                }
                assert _record_exists(connection, record_id), (
                    f"{path.name}: {record_id} is not present in the clean seed"
                )


def test_generator_is_deterministic_and_keeps_links_within_filler(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    first_counts = generate_filler(first)
    second_counts = generate_filler(second)
    assert first_counts == second_counts
    assert first_counts["filler_items.csv"] == 39
    assert first_counts["filler_item_revisions.csv"] == 86
    assert first_counts["filler_bom_lines.csv"] == 56
    assert first_counts["filler_documents.csv"] == 81
    assert {path.name: path.read_bytes() for path in first.glob("*.csv")} == {
        path.name: path.read_bytes() for path in second.glob("*.csv")
    }
    with (first / "filler_bom_lines.csv").open(encoding="utf-8", newline="") as file:
        parent_ids = {row["parent_item_revision_id"] for row in csv.DictReader(file)}
    assert parent_ids <= {"SA-INSHAFT-001.A", "SA-OUTSHAFT-001.A"}
    with (first / "filler_relationships.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        rows = list(csv.DictReader(file))
    assert all(
        row["source_item_revision_id"].startswith("FILLER-PART-") for row in rows
    )
    assert all(row["target_document_revision_id"].endswith(".A") for row in rows)


def test_defect_overlay_isolated_and_contains_only_expected_missing_reference(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "overlay.db"
    snapshots = []
    for _ in range(2):
        test_engine = create_engine(URL.create("sqlite", database=str(database_path)))
        event.listen(test_engine, "connect", configure_sqlite_connection)
        try:
            seed_database(database_engine=test_engine)
        finally:
            test_engine.dispose()

        clean_conn = sqlite3.connect(database_path)
        try:
            assert (
                clean_conn.execute(
                    "SELECT count(*) FROM item WHERE item_id LIKE '%-900'"
                ).fetchone()[0]
                == 0
            )
        finally:
            clean_conn.close()

        counts = load_defects(database_path, DEFECT_DIR)
        assert counts == {
            "item": 6,
            "item_revision": 8,
            "document": 2,
            "document_revision": 2,
            "bom_line": 8,
            "relationship": 2,
        }
        snapshot = {}
        with sqlite3.connect(database_path) as connection:
            for table in (
                "item",
                "item_revision",
                "document",
                "document_revision",
                "bom_line",
                "relationship",
            ):
                snapshot[table] = connection.execute(
                    f'SELECT count(*) FROM "{table}"'
                ).fetchone()[0]
        snapshots.append(snapshot)
    assert snapshots[0] == snapshots[1]

    test_engine = create_engine(URL.create("sqlite", database=str(database_path)))
    event.listen(test_engine, "connect", configure_sqlite_connection)
    try:
        with test_engine.connect() as connection:
            assert connection.scalar(text("PRAGMA foreign_keys")) == 1
            assert connection.scalar(text("PRAGMA ignore_check_constraints")) == 0
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM bom_line b "
                        "LEFT JOIN item_revision c ON c.item_revision_id = b.child_item_revision_id "
                        "WHERE c.item_revision_id IS NULL"
                    )
                )
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT child_item_revision_id FROM bom_line "
                        "WHERE bom_line_id = 'BOM-900'"
                    )
                )
                == "PART-GHOST-999"
            )
            assert (
                connection.scalar(
                    text("SELECT count(*) FROM bom_line WHERE quantity = 0")
                )
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM bom_line "
                        "WHERE parent_item_revision_id = 'GEARBOX-ASSY-900.A' "
                        "AND child_item_revision_id = 'FIX-BRKT-001.A'"
                    )
                )
                == 2
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM item_revision "
                        "WHERE item_id = 'FIX-BRKT-001' "
                        "AND lifecycle_state = 'Released' "
                        "AND effectivity_start <= '2024-07-01' "
                        "AND (effectivity_end IS NULL OR effectivity_end > '2024-07-01')"
                    )
                )
                == 2
            )
            assert (
                connection.scalar(text("SELECT count(*) FROM pragma_foreign_key_check"))
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM bom_line b "
                        "JOIN item_revision i ON i.item_revision_id = b.child_item_revision_id "
                        "WHERE b.bom_line_id = 'BOM-901' AND i.lifecycle_state = 'Obsolete'"
                    )
                )
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM relationship r "
                        "JOIN item_revision linked "
                        "ON linked.item_revision_id = r.source_item_revision_id "
                        "JOIN item_revision current ON current.item_id = linked.item_id "
                        "AND current.lifecycle_state = 'Released' "
                        "WHERE r.relationship_id = 'REL-900' "
                        "AND linked.revision_code = 'A' AND current.revision_code = 'B' "
                        "AND r.target_document_revision_id = 'DRW-FIX-001.B'"
                    )
                )
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM relationship r "
                        "JOIN document_revision d "
                        "ON d.document_revision_id = r.target_document_revision_id "
                        "JOIN item_revision i ON i.item_revision_id = r.source_item_revision_id "
                        "WHERE r.relationship_id = 'REL-901' "
                        "AND d.issue_date < i.released_at"
                    )
                )
                == 1
            )
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM bom_line a JOIN bom_line b "
                        "ON a.parent_item_revision_id = b.parent_item_revision_id "
                        "AND a.child_item_revision_id = b.child_item_revision_id "
                        "AND a.bom_line_id < b.bom_line_id "
                        "WHERE a.bom_line_id IN ('BOM-905', 'BOM-906')"
                    )
                )
                == 1
            )
    finally:
        test_engine.dispose()


def test_defect_manifest_records_resolve_after_overlay(tmp_path: Path) -> None:
    manifest_path = DEFAULT_SEED_DIR / "defect_manifest.json"
    if not manifest_path.exists():
        pytest.skip(
            "defect manifest is reserved for human-authored evaluation ground truth"
        )

    database_path = tmp_path / "manifest.db"
    test_engine = create_engine(URL.create("sqlite", database=str(database_path)))
    event.listen(test_engine, "connect", configure_sqlite_connection)
    try:
        seed_database(database_engine=test_engine)
    finally:
        test_engine.dispose()
    load_defects(database_path, DEFECT_DIR)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert {defect["defect_id"] for defect in manifest} == {
        f"D-{number:02d}" for number in range(1, 10)
    }
    assert len(manifest) == 9
    expected_missing = {
        record_id
        for defect in manifest
        for record_id in defect.get("expected_missing", [])
    }
    assert expected_missing == {"PART-GHOST-999"}
    for defect in manifest:
        assert defect["detection_stage"] in {"static", "runtime"}
        assert defect["expected_severity"] in {"BLOCK", "WARN", "REJECT"}
        assert defect["records"]

    test_engine = create_engine(URL.create("sqlite", database=str(database_path)))
    event.listen(test_engine, "connect", configure_sqlite_connection)
    try:
        with test_engine.connect() as connection:
            for defect in manifest:
                for record_id in defect["records"]:
                    if record_id not in expected_missing:
                        assert _record_exists(connection, record_id), (
                            f"{defect['defect_id']}: {record_id} is not present"
                        )
    finally:
        test_engine.dispose()


@pytest.fixture
def sqlite_engine():
    engine = create_engine("sqlite:///:memory:")
    event.listen(engine, "connect", configure_sqlite_connection)
    yield engine
    engine.dispose()
