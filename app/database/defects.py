"""Load intentionally invalid records through an isolated SQLite connection."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from app.database.connection import DATABASE_PATH

DEFECT_TABLES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "01_items.csv",
        "item",
        ("item_id", "name", "category", "description", "unit", "owner_function"),
    ),
    (
        "02_item_revisions.csv",
        "item_revision",
        (
            "item_revision_id",
            "item_id",
            "revision_code",
            "lifecycle_state",
            "created_at",
            "released_at",
            "effectivity_start",
            "effectivity_end",
        ),
    ),
    (
        "03_documents.csv",
        "document",
        ("document_id", "title", "document_type", "owner_function", "controlled_flag"),
    ),
    (
        "04_document_revisions.csv",
        "document_revision",
        (
            "document_revision_id",
            "document_id",
            "revision_code",
            "lifecycle_state",
            "file_uri",
            "checksum",
            "issue_date",
        ),
    ),
    (
        "05_bom_lines.csv",
        "bom_line",
        (
            "bom_line_id",
            "parent_item_revision_id",
            "child_item_revision_id",
            "quantity",
            "find_number",
            "effectivity_start",
            "effectivity_end",
        ),
    ),
    (
        "06_relationships.csv",
        "relationship",
        (
            "relationship_id",
            "source_item_revision_id",
            "source_document_revision_id",
            "target_document_revision_id",
            "target_supplier_id",
            "relationship_type",
            "provenance",
        ),
    ),
)


class DefectLoadError(ValueError):
    """The isolated defect fixture could not be applied."""


def _read_rows(
    path: Path, expected_fields: tuple[str, ...]
) -> list[tuple[str | None, ...]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if tuple(reader.fieldnames or ()) != expected_fields:
                raise DefectLoadError(
                    f"{path.name}: expected columns {expected_fields}, "
                    f"got {tuple(reader.fieldnames or ())}"
                )
            return [
                tuple(row[field] or None for field in expected_fields) for row in reader
            ]
    except OSError as exc:
        raise DefectLoadError(f"{path.name}: cannot open defect file: {exc}") from exc


def load_defects(
    database_path: str | Path | None = None,
    folder: Path = Path("data/seed/defects"),
) -> dict[str, int]:
    """Apply fixture CSVs while relaxing constraints only on this connection."""
    target_path = Path(database_path) if database_path is not None else DATABASE_PATH
    if str(target_path) == ":memory:":
        raise DefectLoadError("defect overlay requires a file-backed SQLite database")
    if not folder.is_dir():
        raise DefectLoadError(f"{folder}: defect fixture directory does not exist")
    prepared = [
        (filename, table, fields, _read_rows(folder / filename, fields))
        for filename, table, fields in DEFECT_TABLES
    ]
    try:
        connection = sqlite3.connect(str(target_path))
    except sqlite3.Error as exc:
        raise DefectLoadError(
            f"cannot open SQLite database {target_path}: {exc}"
        ) from exc

    counts: dict[str, int] = {}
    try:
        connection.execute("PRAGMA foreign_keys=OFF")
        connection.execute("PRAGMA ignore_check_constraints=ON")
        for filename, table, fields, rows in prepared:
            if not rows:
                raise DefectLoadError(f"{filename}: defect file contains no records")
            columns = ", ".join(f'"{field}"' for field in fields)
            placeholders = ", ".join("?" for _ in fields)
            statement = f'INSERT INTO "{table}" ({columns}) VALUES ({placeholders})'
            try:
                connection.executemany(statement, rows)
            except sqlite3.Error as exc:
                raise DefectLoadError(
                    f"{filename}: database insert failed: {exc}"
                ) from exc
            counts[table] = len(rows)
        connection.commit()
    except sqlite3.Error as exc:
        connection.rollback()
        raise DefectLoadError(f"defect overlay failed: {exc}") from exc
    except DefectLoadError:
        connection.rollback()
        raise
    finally:
        connection.close()
    return counts
