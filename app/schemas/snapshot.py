"""Plain PLM rows used to build deterministic dependency graphs."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.schemas.plm import (
    DOCUMENT_REVISION_ID_PATTERN,
    ITEM_ID_PATTERN,
    ITEM_REVISION_ID_PATTERN,
    RELATIONSHIP_ID_PATTERN,
    SUPPLIER_ID_PATTERN,
    DocumentRevisionOut,
    ItemRevisionOut,
    ProvenanceValue,
    RelationshipTypeValue,
)

CONFIGURATION_ID_PATTERN = r"^CFG-[A-Z0-9]+-\d{3}$"
BOM_LINE_ID_PATTERN = r"^BOM-\d{3}$"


class SnapshotRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SnapshotBOMLine(SnapshotRow):
    bom_line_id: str
    parent_item_revision_id: str
    child_item_revision_id: str
    quantity: Decimal
    find_number: str | None = None
    effectivity_start: date | None = None
    effectivity_end: date | None = None

    @field_validator("bom_line_id")
    @classmethod
    def validate_bom_line_id(cls, value: str) -> str:
        if not re.fullmatch(BOM_LINE_ID_PATTERN, value):
            raise ValueError("bom_line_id does not match the data-dictionary ID format")
        return value

    @field_validator("parent_item_revision_id", "child_item_revision_id")
    @classmethod
    def validate_item_revision_id(cls, value: str) -> str:
        if not (
            re.fullmatch(ITEM_REVISION_ID_PATTERN, value)
            or re.fullmatch(ITEM_ID_PATTERN, value)
        ):
            raise ValueError(
                "BOM endpoint does not match an item or item-revision ID format"
            )
        return value


class SnapshotRelationship(SnapshotRow):
    relationship_id: str
    source_item_revision_id: str | None = None
    source_document_revision_id: str | None = None
    target_document_revision_id: str | None = None
    target_supplier_id: str | None = None
    relationship_type: RelationshipTypeValue
    provenance: ProvenanceValue

    @field_validator("relationship_id")
    @classmethod
    def validate_relationship_id(cls, value: str) -> str:
        if not re.fullmatch(RELATIONSHIP_ID_PATTERN, value):
            raise ValueError(
                "relationship_id does not match the data-dictionary ID format"
            )
        return value

    @field_validator("source_item_revision_id")
    @classmethod
    def validate_source_item_revision_id(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(ITEM_REVISION_ID_PATTERN, value):
            raise ValueError("source item ID is not a valid item-revision ID")
        return value

    @field_validator("source_document_revision_id", "target_document_revision_id")
    @classmethod
    def validate_document_revision_id(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(DOCUMENT_REVISION_ID_PATTERN, value):
            raise ValueError(
                "document revision ID does not match the data-dictionary format"
            )
        return value

    @field_validator("target_supplier_id")
    @classmethod
    def validate_target_supplier_id(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(SUPPLIER_ID_PATTERN, value):
            raise ValueError("target supplier ID is not a valid supplier ID")
        return value

    @model_validator(mode="after")
    def validate_endpoints(self) -> SnapshotRelationship:
        if (self.source_item_revision_id is None) == (
            self.source_document_revision_id is None
        ):
            raise ValueError("relationship must have exactly one source endpoint")
        if (self.target_document_revision_id is None) == (
            self.target_supplier_id is None
        ):
            raise ValueError("relationship must have exactly one target endpoint")
        return self

    @property
    def source_id(self) -> str:
        source_id = self.source_item_revision_id or self.source_document_revision_id
        if source_id is None:
            raise ValueError("relationship has no source endpoint")
        return source_id

    @property
    def target_id(self) -> str:
        target_id = self.target_document_revision_id or self.target_supplier_id
        if target_id is None:
            raise ValueError("relationship has no target endpoint")
        return target_id


class SnapshotSupplier(SnapshotRow):
    supplier_id: str
    name: str
    approval_status: str
    commodity: str | None = None
    site: str | None = None

    @field_validator("supplier_id")
    @classmethod
    def validate_supplier_id(cls, value: str) -> str:
        if not re.fullmatch(SUPPLIER_ID_PATTERN, value):
            raise ValueError("supplier_id does not match the data-dictionary ID format")
        return value


class SnapshotSupplierPart(SnapshotRow):
    supplier_id: str
    item_id: str
    approval_status: str
    valid_from: date
    valid_to: date | None = None

    @field_validator("supplier_id")
    @classmethod
    def validate_supplier_id(cls, value: str) -> str:
        if not re.fullmatch(SUPPLIER_ID_PATTERN, value):
            raise ValueError("supplier_id does not match the data-dictionary ID format")
        return value

    @field_validator("item_id")
    @classmethod
    def validate_item_id(cls, value: str) -> str:
        if not re.fullmatch(ITEM_ID_PATTERN, value):
            raise ValueError("item_id does not match the data-dictionary ID format")
        return value


class SnapshotConfiguration(SnapshotRow):
    config_id: str
    name: str
    top_item_revision_id: str
    effectivity_start: date | None = None
    effectivity_end: date | None = None

    @field_validator("config_id")
    @classmethod
    def validate_config_id(cls, value: str) -> str:
        if not re.fullmatch(CONFIGURATION_ID_PATTERN, value):
            raise ValueError("config_id does not match the data-dictionary ID format")
        return value

    @field_validator("top_item_revision_id")
    @classmethod
    def validate_top_item_revision_id(cls, value: str) -> str:
        if not re.fullmatch(ITEM_REVISION_ID_PATTERN, value):
            raise ValueError(
                "top_item_revision_id does not match the data-dictionary ID format"
            )
        return value


class PLMSnapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_revisions: list[ItemRevisionOut]
    document_revisions: list[DocumentRevisionOut]
    bom_lines: list[SnapshotBOMLine]
    relationships: list[SnapshotRelationship]
    suppliers: list[SnapshotSupplier]
    supplier_parts: list[SnapshotSupplierPart]
    configurations: list[SnapshotConfiguration]

    @property
    def snapshot_hash(self) -> str:
        data: dict[str, Any] = self.model_dump(mode="json")
        primary_keys = {
            "item_revisions": ("item_revision_id",),
            "document_revisions": ("document_revision_id",),
            "bom_lines": ("bom_line_id",),
            "relationships": ("relationship_id",),
            "suppliers": ("supplier_id",),
            "supplier_parts": ("supplier_id", "item_id", "valid_from"),
            "configurations": ("config_id",),
        }
        for field_name, key_fields in primary_keys.items():
            data[field_name].sort(
                key=lambda row: tuple(row[field] for field in key_fields)
            )
        canonical_json = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
