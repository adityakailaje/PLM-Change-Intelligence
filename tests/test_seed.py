import csv

import pytest
from sqlalchemy import create_engine, event, inspect, text

from app.database.connection import configure_sqlite_connection
from app.database.models import Base
from app.database.seed import SeedLoadError, seed_database

CSV_CONTENTS = {
    "items.csv": (
        "item_id,name,category,description,unit,owner_function",
        [
            "ITEM-TEST-001,Test assembly,assembly,,,design",
            "ITEM-TEST-002,Test component,component,,,design",
        ],
    ),
    "item_revisions.csv": (
        "item_revision_id,item_id,revision_code,lifecycle_state,created_at,released_at,effectivity_start,effectivity_end",
        [
            "ITEM-TEST-001.A,ITEM-TEST-001,A,Released,2026-01-01T00:00:00Z,2026-01-01T00:00:00Z,,",
            "ITEM-TEST-002.A,ITEM-TEST-002,A,Released,2026-01-01T00:00:00Z,2026-01-01T00:00:00Z,,",
        ],
    ),
    "documents.csv": (
        "document_id,title,document_type,owner_function,controlled_flag",
        ["CAD-TEST-001,Test CAD,CAD,design,true"],
    ),
    "document_revisions.csv": (
        "document_revision_id,document_id,revision_code,lifecycle_state,file_uri,checksum,issue_date",
        ["CAD-TEST-001.A,CAD-TEST-001,A,Released,,,2026-01-01"],
    ),
    "suppliers.csv": (
        "supplier_id,name,approval_status,commodity,site",
        ["VND-001,Test supplier,Approved,,"],
    ),
    "users.csv": ("user_id,role_id", ["u_test,role_test"]),
    "ecrs.csv": (
        "ecr_id,requester_id,target_item_id,change_type,old_value,proposed_value,reason,effectivity_start,effectivity_end,status",
        [
            "ECR-024,u_test,ITEM-TEST-001,dimensional_change,wall thickness: 4 mm,wall thickness: 5 mm,Test reason,,,Submitted",
            "ECR-031,u_test,ITEM-TEST-002,material_grade_change,material grade: STL-G1,material grade: STL-G2,,,,NeedsClarification",
        ],
    ),
    "roles.csv": ("role_id", ["role_test"]),
    "bom_lines.csv": (
        "bom_line_id,parent_item_revision_id,child_item_revision_id,quantity,find_number,effectivity_start,effectivity_end",
        ["BOM-001,ITEM-TEST-001.A,ITEM-TEST-002.A,1,,,"],
    ),
    "relationships.csv": (
        "relationship_id,source_item_revision_id,source_document_revision_id,target_document_revision_id,target_supplier_id,relationship_type,provenance",
        ["REL-001,ITEM-TEST-001.A,,CAD-TEST-001.A,,described_by,stored"],
    ),
    "supplier_parts.csv": (
        "supplier_id,item_id,approval_status,valid_from,valid_to",
        ["VND-001,ITEM-TEST-002,Approved,2026-01-01,"],
    ),
    "configurations.csv": (
        "config_id,name,top_item_revision_id,effectivity_start,effectivity_end",
        ["CFG-TEST-001,Test configuration,ITEM-TEST-001.A,,"],
    ),
    "configuration_items.csv": (
        "config_id,item_revision_id",
        [
            "CFG-TEST-001,ITEM-TEST-001.A",
            "CFG-TEST-001,ITEM-TEST-002.A",
        ],
    ),
}


def _write_seed_files(seed_dir, *, missing_child: bool = False) -> None:
    seed_dir.mkdir()
    for filename, (header, rows) in CSV_CONTENTS.items():
        if missing_child and filename == "bom_lines.csv":
            rows = ["BOM-001,ITEM-TEST-001.A,ITEM-MISSING-001.A,1,,,"]
        with (seed_dir / filename).open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(header.split(","))
            for row in rows:
                writer.writerow(row.split(","))


@pytest.fixture
def sqlite_engine():
    engine = create_engine("sqlite:///:memory:")
    event.listen(engine, "connect", configure_sqlite_connection)
    yield engine
    engine.dispose()


def test_seed_loader_rebuilds_and_loads_every_csv_twice(tmp_path, sqlite_engine) -> None:
    seed_dir = tmp_path / "seed"
    _write_seed_files(seed_dir)

    first_counts = seed_database(seed_dir, sqlite_engine)
    second_counts = seed_database(seed_dir, sqlite_engine)

    assert first_counts == second_counts
    assert first_counts["item"] == 2
    assert first_counts["item_revision"] == 2
    assert first_counts["bom_line"] == 1
    assert first_counts["relationship"] == 1
    assert first_counts["configuration_item"] == 2
    assert first_counts["roles_catalog"] == 1
    assert set(Base.metadata.tables) == set(inspect(sqlite_engine).get_table_names())
    with sqlite_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM bom_line")) == 1
        assert connection.scalar(text("SELECT count(*) FROM relationship")) == 1
        assert connection.scalar(text("SELECT count(*) FROM configuration_item")) == 2


def test_seeded_structure_supports_where_used_and_configuration_trace(
    tmp_path, sqlite_engine
) -> None:
    seed_dir = tmp_path / "seed"
    _write_seed_files(seed_dir)
    seed_database(seed_dir, sqlite_engine)

    with sqlite_engine.connect() as connection:
        housing_parents = set(
            connection.scalars(
                text(
                    "SELECT parent_item_revision_id FROM bom_line "
                    "WHERE child_item_revision_id = 'ITEM-TEST-002.A'"
                )
            )
        )
        configuration_roots = set(
            connection.scalars(
                text(
                    "SELECT DISTINCT pc.top_item_revision_id "
                    "FROM product_configuration pc "
                    "JOIN configuration_item ci ON ci.config_id = pc.config_id "
                    "WHERE ci.item_revision_id = 'ITEM-TEST-002.A'"
                )
            )
        )

    assert housing_parents == {"ITEM-TEST-001.A"}
    assert configuration_roots == {"ITEM-TEST-001.A"}


def test_seed_loader_reports_file_and_row_for_fk_failure(tmp_path, sqlite_engine) -> None:
    seed_dir = tmp_path / "seed"
    _write_seed_files(seed_dir, missing_child=True)

    with pytest.raises(SeedLoadError, match=r"bom_lines\.csv:2: database constraint failed"):
        seed_database(seed_dir, sqlite_engine)


def test_seed_loader_rejects_empty_templates_before_rebuilding(tmp_path, sqlite_engine) -> None:
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    Base.metadata.create_all(sqlite_engine)
    for filename, (header, _) in CSV_CONTENTS.items():
        (seed_dir / filename).write_text(header + "\n", encoding="utf-8")

    with pytest.raises(SeedLoadError, match=r"items\.csv:1: seed file has a header but no records"):
        seed_database(seed_dir, sqlite_engine)

    assert set(inspect(sqlite_engine).get_table_names()) == set(Base.metadata.tables)


def test_day_five_clean_seed_covers_scenario_records(sqlite_engine) -> None:
    counts = seed_database(database_engine=sqlite_engine)

    assert counts == {
        "item": 50,
        "item_revision": 101,
        "document": 100,
        "document_revision": 100,
        "supplier": 8,
        "user_role": 8,
        "ecr": 3,
        "bom_line": 70,
        "relationship": 98,
        "supplier_part": 42,
        "product_configuration": 2,
        "configuration_item": 15,
        "roles_catalog": 8,
    }

    with sqlite_engine.connect() as connection:
        housing_parents = set(
            connection.scalars(
                text(
                    "SELECT parent_item_revision_id FROM bom_line "
                    "WHERE child_item_revision_id = 'GBX-HSG-001.B'"
                )
            )
        )
        bearing_parents = set(
            connection.scalars(
                text(
                    "SELECT parent_item_revision_id FROM bom_line "
                    "WHERE child_item_revision_id = 'BEARING-001.C'"
                )
            )
        )
        housing_configurations = set(
            connection.scalars(
                text(
                    "SELECT ci.config_id FROM configuration_item ci "
                    "WHERE ci.item_revision_id = 'GBX-HSG-001.B'"
                )
            )
        )
        unlinked_target_grade = connection.scalar(
            text(
                "SELECT count(*) FROM relationship "
                "WHERE target_document_revision_id = 'SPEC-MAT-STL-002.A'"
            )
        )
        stored_assembly_instruction = connection.scalar(
            text(
                "SELECT count(*) FROM relationship "
                "WHERE target_document_revision_id = 'WI-ASSY-001.A'"
            )
        )
        scenario_states = dict(
            connection.execute(text("SELECT ecr_id, status FROM ecr")).all()
        )

    assert housing_parents == {"GEARBOX-ASSY-001.C", "GEARBOX-ASSY-002.A"}
    assert bearing_parents == {"SA-INSHAFT-001.A", "SA-OUTSHAFT-001.A"}
    assert housing_configurations == {"CFG-STD-001", "CFG-HD-001"}
    assert unlinked_target_grade == 0
    assert stored_assembly_instruction == 0
    assert scenario_states == {
        "ECR-024": "Submitted",
        "ECR-031": "NeedsClarification",
        "ECR-037": "NeedsClarification",
    }
