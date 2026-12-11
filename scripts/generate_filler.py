"""Generate deterministic, isolated filler records for the clean PLM seed."""

from __future__ import annotations

import csv
import random
from pathlib import Path

from faker import Faker

ROOT = Path(__file__).resolve().parents[1]
SEED_DIR = ROOT / "data" / "seed"
VOCAB_FILE = SEED_DIR / "vocab.txt"
PROTECTED_IDS_FILE = ROOT / "data" / "change_scenarios" / "protected_ids.txt"

ITEM_COUNT = 39
BOM_LINE_COUNT = 56
CAD_COUNT = 28
DRAWING_COUNT = 28
SPECIFICATION_COUNT = 11
PROCESS_PLAN_COUNT = 7
INSPECTION_PLAN_COUNT = 7
FILLER_SUPPLIER_IDS = ("VND-002", "VND-004", "VND-007", "VND-008")
ROOT_REVISIONS = ("SA-INSHAFT-001.A", "SA-OUTSHAFT-001.A")

ITEM_FIELDS = ("item_id", "name", "category", "description", "unit", "owner_function")
REVISION_FIELDS = (
    "item_revision_id",
    "item_id",
    "revision_code",
    "lifecycle_state",
    "created_at",
    "released_at",
    "effectivity_start",
    "effectivity_end",
)
BOM_FIELDS = (
    "bom_line_id",
    "parent_item_revision_id",
    "child_item_revision_id",
    "quantity",
    "find_number",
    "effectivity_start",
    "effectivity_end",
)
DOCUMENT_FIELDS = (
    "document_id",
    "title",
    "document_type",
    "owner_function",
    "controlled_flag",
)
DOCUMENT_REVISION_FIELDS = (
    "document_revision_id",
    "document_id",
    "revision_code",
    "lifecycle_state",
    "file_uri",
    "checksum",
    "issue_date",
)
RELATIONSHIP_FIELDS = (
    "relationship_id",
    "source_item_revision_id",
    "source_document_revision_id",
    "target_document_revision_id",
    "target_supplier_id",
    "relationship_type",
    "provenance",
)
SUPPLIER_FIELDS = ("supplier_id", "name", "approval_status", "commodity", "site")
SUPPLIER_PART_FIELDS = (
    "supplier_id",
    "item_id",
    "approval_status",
    "valid_from",
    "valid_to",
)


def _read_lines(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def _write_csv(
    path: Path, fields: tuple[str, ...], rows: list[dict[str, object]]
) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def generate_filler(
    output_dir: Path = SEED_DIR,
    vocab_file: Path = VOCAB_FILE,
    protected_ids_file: Path = PROTECTED_IDS_FILE,
) -> dict[str, int]:
    random.seed(42)
    Faker.seed(42)
    fake = Faker()
    vocab = _read_lines(vocab_file)
    protected_ids = set(_read_lines(protected_ids_file))
    if not vocab:
        raise ValueError(f"{vocab_file} contains no component names")

    output_dir.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, object]] = []
    revisions: list[dict[str, object]] = []
    current_revision_by_item: dict[str, str] = {}
    for index in range(1, ITEM_COUNT + 1):
        item_id = f"FILLER-PART-{index:03d}"
        if item_id in protected_ids:
            raise ValueError(f"generated ID is protected: {item_id}")
        items.append(
            {
                "item_id": item_id,
                "name": f"{random.choice(vocab)} {index:03d}",
                "category": "component",
                "description": "Synthetic filler component; not a scenario target.",
                "unit": "each",
                "owner_function": "manufacturing",
            }
        )
        revision_count = 3 if index > ITEM_COUNT - 8 else 2
        current_code = chr(ord("A") + revision_count - 1)
        current_revision_by_item[item_id] = f"{item_id}.{current_code}"
        for revision_index in range(revision_count):
            code = chr(ord("A") + revision_index)
            is_current = revision_index == revision_count - 1
            revisions.append(
                {
                    "item_revision_id": f"{item_id}.{code}",
                    "item_id": item_id,
                    "revision_code": code,
                    "lifecycle_state": "Released" if is_current else "Superseded",
                    "created_at": f"{2023 + revision_index}-01-01T00:00:00Z",
                    "released_at": f"{2023 + revision_index}-06-01T00:00:00Z",
                    "effectivity_start": f"{2023 + revision_index}-06-01",
                    "effectivity_end": ""
                    if is_current
                    else f"{2024 + revision_index}-01-01",
                }
            )

    bom_lines: list[dict[str, object]] = []
    for index in range(1, BOM_LINE_COUNT + 1):
        item_index = index if index <= ITEM_COUNT else index - ITEM_COUNT
        item_id = f"FILLER-PART-{item_index:03d}"
        parent = ROOT_REVISIONS[
            (item_index + (index > ITEM_COUNT)) % len(ROOT_REVISIONS)
        ]
        bom_lines.append(
            {
                "bom_line_id": f"BOM-{14 + index:03d}",
                "parent_item_revision_id": parent,
                "child_item_revision_id": current_revision_by_item[item_id],
                "quantity": 1 + (index % 4),
                "find_number": f"F{index:03d}",
                "effectivity_start": "",
                "effectivity_end": "",
            }
        )

    document_specs: list[tuple[str, int, str]] = [
        ("CAD", CAD_COUNT, "design"),
        ("DRW", DRAWING_COUNT, "design"),
        ("SPEC", SPECIFICATION_COUNT, "quality"),
        ("PP", PROCESS_PLAN_COUNT, "manufacturing"),
        ("IP", INSPECTION_PLAN_COUNT, "quality"),
    ]
    documents: list[dict[str, object]] = []
    document_revisions: list[dict[str, object]] = []
    relationships: list[dict[str, object]] = []
    relationship_number = 17
    assignments = (
        ("CAD", CAD_COUNT, "described_by"),
        ("DRW", DRAWING_COUNT, "described_by"),
        ("SPEC", SPECIFICATION_COUNT, "specified_by"),
        ("PP", PROCESS_PLAN_COUNT, "manufactured_by"),
        ("IP", INSPECTION_PLAN_COUNT, "inspected_by"),
    )
    document_index = 0
    for prefix, count, owner_function in document_specs:
        for sequence in range(1, count + 1):
            document_index += 1
            document_id = f"{prefix}-FILLER-{sequence:03d}"
            revision_id = f"{document_id}.A"
            attached_item = f"FILLER-PART-{((document_index - 1) % ITEM_COUNT) + 1:03d}"
            if document_id in protected_ids or revision_id in protected_ids:
                raise ValueError(f"generated document ID is protected: {document_id}")
            documents.append(
                {
                    "document_id": document_id,
                    "title": f"Filler {prefix} record {sequence:03d}",
                    "document_type": prefix,
                    "owner_function": owner_function,
                    "controlled_flag": "true",
                }
            )
            document_revisions.append(
                {
                    "document_revision_id": revision_id,
                    "document_id": document_id,
                    "revision_code": "A",
                    "lifecycle_state": "Released",
                    "file_uri": "",
                    "checksum": "",
                    "issue_date": "2026-01-01",
                }
            )
            relationship_number += 1
            relationship_type = next(
                relationship
                for doc_prefix, _, relationship in assignments
                if doc_prefix == prefix
            )
            relationships.append(
                {
                    "relationship_id": f"REL-{relationship_number:03d}",
                    "source_item_revision_id": current_revision_by_item[attached_item],
                    "source_document_revision_id": "",
                    "target_document_revision_id": revision_id,
                    "target_supplier_id": "",
                    "relationship_type": relationship_type,
                    "provenance": "stored",
                }
            )

    suppliers = [
        {
            "supplier_id": supplier_id,
            "name": f"Filler Supplier {supplier_id[-3:]}",
            "approval_status": "NotSpecified",
            "commodity": "General components",
            "site": fake.city(),
        }
        for supplier_id in FILLER_SUPPLIER_IDS
    ]
    supplier_parts = [
        {
            "supplier_id": FILLER_SUPPLIER_IDS[(index - 1) % len(FILLER_SUPPLIER_IDS)],
            "item_id": f"FILLER-PART-{index:03d}",
            "approval_status": "UnderEvaluation",
            "valid_from": "2026-01-01",
            "valid_to": "",
        }
        for index in range(1, ITEM_COUNT + 1)
    ]

    generated_ids = {row["item_id"] for row in items} | {
        row["item_revision_id"] for row in revisions
    }
    generated_ids |= {row["document_id"] for row in documents}
    generated_ids |= {row["document_revision_id"] for row in document_revisions}
    if generated_ids & protected_ids:
        raise ValueError(
            f"generated filler IDs collide with protected IDs: {generated_ids & protected_ids}"
        )
    if any(
        row["source_item_revision_id"] not in generated_ids
        or row["target_document_revision_id"] not in generated_ids
        for row in relationships
    ):
        raise ValueError(
            "filler document relationships must reference filler records only"
        )

    datasets = {
        "filler_items.csv": (ITEM_FIELDS, items),
        "filler_item_revisions.csv": (REVISION_FIELDS, revisions),
        "filler_bom_lines.csv": (BOM_FIELDS, bom_lines),
        "filler_documents.csv": (DOCUMENT_FIELDS, documents),
        "filler_document_revisions.csv": (DOCUMENT_REVISION_FIELDS, document_revisions),
        "filler_relationships.csv": (RELATIONSHIP_FIELDS, relationships),
        "filler_suppliers.csv": (SUPPLIER_FIELDS, suppliers),
        "filler_supplier_parts.csv": (SUPPLIER_PART_FIELDS, supplier_parts),
    }
    for filename, (fields, rows) in datasets.items():
        _write_csv(output_dir / filename, fields, rows)
    return {filename: len(rows) for filename, (_, rows) in datasets.items()}


if __name__ == "__main__":
    for filename, count in generate_filler().items():
        print(f"{filename}: {count}")
