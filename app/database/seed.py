"""Load manually authored clean-seed CSV records into the SQLite database."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.database.connection import create_sqlite_engine, engine
from app.database.defects import DefectLoadError, load_defects
from app.database.init_db import initialize_database
from app.database.models import (
    ECR,
    BOMLine,
    ConfigurationItem,
    Document,
    DocumentRevision,
    Item,
    ItemRevision,
    ProductConfiguration,
    Relationship,
    Supplier,
    SupplierPart,
    UserRole,
)
from app.schemas.seed import (
    BOMLineSeed,
    ConfigurationItemSeed,
    ConfigurationSeed,
    DocumentRevisionSeed,
    DocumentSeed,
    ECRSeed,
    ItemRevisionSeed,
    ItemSeed,
    RelationshipSeed,
    RoleSeed,
    SupplierPartSeed,
    SupplierSeed,
    UserRoleSeed,
)

DEFAULT_SEED_DIR = Path("data/seed")


@dataclass(frozen=True)
class SeedSpec:
    filename: str
    schema: type[BaseModel]
    model: type
    table_name: str
    required: bool = True


SEED_SPECS = (
    SeedSpec("items.csv", ItemSeed, Item, "item"),
    SeedSpec("filler_items.csv", ItemSeed, Item, "item", required=False),
    SeedSpec("item_revisions.csv", ItemRevisionSeed, ItemRevision, "item_revision"),
    SeedSpec(
        "filler_item_revisions.csv",
        ItemRevisionSeed,
        ItemRevision,
        "item_revision",
        required=False,
    ),
    SeedSpec("documents.csv", DocumentSeed, Document, "document"),
    SeedSpec(
        "filler_documents.csv", DocumentSeed, Document, "document", required=False
    ),
    SeedSpec(
        "document_revisions.csv",
        DocumentRevisionSeed,
        DocumentRevision,
        "document_revision",
    ),
    SeedSpec(
        "filler_document_revisions.csv",
        DocumentRevisionSeed,
        DocumentRevision,
        "document_revision",
        required=False,
    ),
    SeedSpec("suppliers.csv", SupplierSeed, Supplier, "supplier"),
    SeedSpec(
        "filler_suppliers.csv", SupplierSeed, Supplier, "supplier", required=False
    ),
    SeedSpec("users.csv", UserRoleSeed, UserRole, "user_role"),
    SeedSpec("ecrs.csv", ECRSeed, ECR, "ecr"),
    SeedSpec("bom_lines.csv", BOMLineSeed, BOMLine, "bom_line"),
    SeedSpec("filler_bom_lines.csv", BOMLineSeed, BOMLine, "bom_line", required=False),
    SeedSpec("relationships.csv", RelationshipSeed, Relationship, "relationship"),
    SeedSpec(
        "filler_relationships.csv",
        RelationshipSeed,
        Relationship,
        "relationship",
        required=False,
    ),
    SeedSpec("supplier_parts.csv", SupplierPartSeed, SupplierPart, "supplier_part"),
    SeedSpec(
        "filler_supplier_parts.csv",
        SupplierPartSeed,
        SupplierPart,
        "supplier_part",
        required=False,
    ),
    SeedSpec(
        "configurations.csv",
        ConfigurationSeed,
        ProductConfiguration,
        "product_configuration",
    ),
    SeedSpec(
        "configuration_items.csv",
        ConfigurationItemSeed,
        ConfigurationItem,
        "configuration_item",
    ),
)

RowT = TypeVar("RowT", bound=BaseModel)


class SeedLoadError(ValueError):
    """A seed CSV could not be parsed, validated, or inserted."""


def _read_csv(path: Path, schema: type[RowT]) -> list[tuple[int, RowT]]:
    try:
        handle = path.open("r", encoding="utf-8-sig", newline="")
    except OSError as exc:
        raise SeedLoadError(f"{path.name}: cannot open seed file: {exc}") from exc

    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None or any(not name for name in reader.fieldnames):
            raise SeedLoadError(f"{path.name}:1: missing or empty CSV header")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise SeedLoadError(f"{path.name}:1: duplicate CSV column names")

        validated_rows: list[tuple[int, RowT]] = []
        for row in reader:
            row_number = reader.line_num
            try:
                validated_rows.append((row_number, schema.model_validate(row)))
            except ValidationError as exc:
                raise SeedLoadError(
                    f"{path.name}:{row_number}: invalid row: {exc}"
                ) from exc
        return validated_rows


def _load_rows(
    session: Session,
    spec: SeedSpec,
    rows: list[tuple[int, BaseModel]],
) -> None:
    for row_number, row in rows:
        session.add(spec.model(**row.model_dump()))
        try:
            session.flush()
        except SQLAlchemyError as exc:
            raise SeedLoadError(
                f"{spec.filename}:{row_number}: database constraint failed: {exc}"
            ) from exc


def seed_database(
    seed_dir: Path = DEFAULT_SEED_DIR,
    database_engine: Engine | None = None,
    *,
    database_path: str | Path | None = None,
) -> dict[str, int]:
    """Validate all CSV data, rebuild the schema, and load records in FK order."""
    if database_engine is not None and database_path is not None:
        raise ValueError("provide either database_engine or database_path, not both")
    prepared = {
        spec.filename: (
            _read_csv(seed_dir / spec.filename, spec.schema)
            if (seed_dir / spec.filename).exists()
            else []
        )
        for spec in SEED_SPECS
    }
    for spec in SEED_SPECS:
        seed_path = seed_dir / spec.filename
        if not prepared[spec.filename] and (spec.required or seed_path.exists()):
            raise SeedLoadError(
                f"{spec.filename}:1: seed file has a header but no records"
            )
    role_rows = _read_csv(seed_dir / "roles.csv", RoleSeed)
    if not role_rows:
        raise SeedLoadError("roles.csv:1: seed file has a header but no records")
    role_ids: set[str] = set()
    for row_number, role in role_rows:
        if role.role_id in role_ids:
            raise SeedLoadError(
                f"roles.csv:{row_number}: duplicate role_id {role.role_id!r}"
            )
        role_ids.add(role.role_id)
    for row_number, user in prepared["users.csv"]:
        if user.role_id not in role_ids:
            raise SeedLoadError(
                f"users.csv:{row_number}: role_id {user.role_id!r} is missing from roles.csv"
            )

    if database_engine is not None:
        target_engine = database_engine
        owns_engine = False
    elif database_path is not None:
        target_engine = create_sqlite_engine(database_path)
        owns_engine = True
    else:
        target_engine = engine
        owns_engine = False
    try:
        initialize_database(database_engine=target_engine)
        counts: dict[str, int] = {}
        factory = sessionmaker(
            bind=target_engine, autoflush=False, expire_on_commit=False
        )
        with factory.begin() as session:
            for spec in SEED_SPECS:
                rows = prepared[spec.filename]
                _load_rows(session, spec, rows)
                counts[spec.table_name] = counts.get(spec.table_name, 0) + len(rows)
            counts["roles_catalog"] = len(role_rows)
        return counts
    finally:
        if owns_engine:
            target_engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Rebuild and load the PLM seed database."
    )
    parser.add_argument(
        "--with-defects",
        action="store_true",
        help="apply the isolated defect fixture after loading the clean seed",
    )
    parser.add_argument(
        "--database-path",
        type=Path,
        help="SQLite database file path (defaults to ECIA_DB_PATH or data/ecia.db)",
    )
    args = parser.parse_args()
    try:
        counts = seed_database(database_path=args.database_path)
        if args.with_defects:
            selected_database_path = (
                args.database_path
                if args.database_path is not None
                else engine.url.database
            )
            if selected_database_path is None:
                raise SeedLoadError(
                    "defect overlay requires a file-backed SQLite database"
                )
            defect_counts = load_defects(
                Path(selected_database_path), DEFAULT_SEED_DIR / "defects"
            )
            counts.update(
                {f"defect_{name}": count for name, count in defect_counts.items()}
            )
    except (DefectLoadError, SeedLoadError) as exc:
        raise SystemExit(str(exc)) from exc
    for table_name, count in counts.items():
        print(f"{table_name}: {count}")


if __name__ == "__main__":
    main()
