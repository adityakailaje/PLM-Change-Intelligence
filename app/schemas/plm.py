"""Pydantic read models for PLM records and graph query results."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

ITEM_ID_PATTERN = r"^[A-Z]+(-[A-Z]+)*-\d{3}$"
ITEM_REVISION_ID_PATTERN = r"^([A-Z]+(?:-[A-Z]+)*-\d{3})\.([A-Z]+)$"
DOCUMENT_ID_PATTERN = (
    r"^(CAD|DRW|SPEC|PP|IP|FEA|WI|PS|CERT|SUP)-[A-Z]+(-[A-Z]+)*-\d{3}$"
)
DOCUMENT_REVISION_ID_PATTERN = (
    r"^((?:CAD|DRW|SPEC|PP|IP|FEA|WI|PS|CERT|SUP)-[A-Z]+(?:-[A-Z]+)*-\d{3})\.([A-Z]+)$"
)
BOM_LINE_ID_PATTERN = r"^BOM-\d{3}$"
RELATIONSHIP_ID_PATTERN = r"^REL-\d{3}$"
SUPPLIER_ID_PATTERN = r"^VND-\d{3}$"
ECR_ID_PATTERN = r"^ECR-\d{3}$"
ECO_ID_PATTERN = r"^ECO-\d{3}$"
FINDING_ID_PATTERN = r"^IF-\d{3}$"
TASK_ID_PATTERN = r"^TASK-\d{3}$"
APPROVAL_ID_PATTERN = r"^APR-\d{3}$"
AUDIT_EVENT_ID_PATTERN = r"^AUD-\d{3}$"
CONFIGURATION_ID_PATTERN = r"^CFG-[A-Z0-9]+-\d{3}$"
USER_ID_PATTERN = r"^u_[a-z0-9_]+$"
ROLE_ID_PATTERN = r"^role_[a-z0-9_]+$"
REVISION_CODE_PATTERN = r"^[A-Z]+$"

ItemCategoryValue = Literal["component", "assembly"]
LifecycleStateValue = Literal["InWork", "InReview", "Released", "Superseded", "Obsolete"]
RelationshipTypeValue = Literal[
    "described_by",
    "specified_by",
    "manufactured_by",
    "inspected_by",
    "validated_by",
    "instructed_by",
    "purchased_per",
    "certified_by",
    "supplied_by",
]
ProvenanceValue = Literal["stored", "derived", "rule"]

RECORD_ID_PATTERNS: dict[str, str] = {
    "Item": ITEM_ID_PATTERN,
    "ItemRevision": ITEM_REVISION_ID_PATTERN,
    "BOMLine": BOM_LINE_ID_PATTERN,
    "Document": DOCUMENT_ID_PATTERN,
    "DocumentRevision": DOCUMENT_REVISION_ID_PATTERN,
    "Relationship": RELATIONSHIP_ID_PATTERN,
    "Supplier": SUPPLIER_ID_PATTERN,
    "ECR": ECR_ID_PATTERN,
    "ImpactFinding": FINDING_ID_PATTERN,
    "ECO": ECO_ID_PATTERN,
    "WorkflowTask": TASK_ID_PATTERN,
    "Approval": APPROVAL_ID_PATTERN,
    "AuditEvent": AUDIT_EVENT_ID_PATTERN,
    "ProductConfiguration": CONFIGURATION_ID_PATTERN,
    "UserRole": USER_ID_PATTERN,
}


def _validate_id(value: str, pattern: str, field_name: str) -> str:
    if not re.fullmatch(pattern, value):
        raise ValueError(f"{field_name} does not match the data-dictionary ID format")
    return value


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ItemOut(ReadModel):
    item_id: str
    name: str
    category: ItemCategoryValue
    description: str | None = None
    unit: str | None = None
    owner_function: str

    @field_validator("item_id")
    @classmethod
    def validate_item_id(cls, value: str) -> str:
        return _validate_id(value, ITEM_ID_PATTERN, "item_id")


class ItemRevisionOut(ReadModel):
    item_revision_id: str
    item_id: str
    revision_code: str
    lifecycle_state: LifecycleStateValue
    created_at: datetime
    released_at: datetime | None = None
    effectivity_start: date | None = None
    effectivity_end: date | None = None

    @field_validator("item_revision_id")
    @classmethod
    def validate_item_revision_id(cls, value: str) -> str:
        return _validate_id(value, ITEM_REVISION_ID_PATTERN, "item_revision_id")

    @field_validator("item_id")
    @classmethod
    def validate_item_id(cls, value: str) -> str:
        return _validate_id(value, ITEM_ID_PATTERN, "item_id")

    @field_validator("revision_code")
    @classmethod
    def validate_revision_code(cls, value: str) -> str:
        return _validate_id(value, REVISION_CODE_PATTERN, "revision_code")

    @model_validator(mode="after")
    def validate_composed_id(self) -> ItemRevisionOut:
        expected = f"{self.item_id}.{self.revision_code}"
        if self.item_revision_id != expected:
            raise ValueError("item_revision_id must combine item_id and revision_code")
        return self


class BOMLineOut(ReadModel):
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
        return _validate_id(value, BOM_LINE_ID_PATTERN, "bom_line_id")

    @field_validator("parent_item_revision_id", "child_item_revision_id")
    @classmethod
    def validate_item_revision_ids(cls, value: str, info: Any) -> str:
        return _validate_id(value, ITEM_REVISION_ID_PATTERN, info.field_name)

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, value: Decimal) -> Decimal:
        if value <= 0:
            raise ValueError("quantity must be greater than zero")
        return value


class DocumentRevisionOut(ReadModel):
    document_revision_id: str
    document_id: str
    revision_code: str
    lifecycle_state: LifecycleStateValue
    file_uri: str | None = None
    checksum: str | None = None
    issue_date: date | None = None

    @field_validator("document_revision_id")
    @classmethod
    def validate_document_revision_id(cls, value: str) -> str:
        return _validate_id(value, DOCUMENT_REVISION_ID_PATTERN, "document_revision_id")

    @field_validator("document_id")
    @classmethod
    def validate_document_id(cls, value: str) -> str:
        return _validate_id(value, DOCUMENT_ID_PATTERN, "document_id")

    @field_validator("revision_code")
    @classmethod
    def validate_revision_code(cls, value: str) -> str:
        return _validate_id(value, REVISION_CODE_PATTERN, "revision_code")

    @model_validator(mode="after")
    def validate_composed_id(self) -> DocumentRevisionOut:
        expected = f"{self.document_id}.{self.revision_code}"
        if self.document_revision_id != expected:
            raise ValueError("document_revision_id must combine document_id and revision_code")
        return self


# TODO: Confirm generic related-record fields with the API consumer.
class RelatedRecordOut(ReadModel):
    record_type: str
    record_id: str
    relationship_id: str | None = None
    relationship_type: RelationshipTypeValue | None = None
    provenance: ProvenanceValue | None = None
    name: str | None = None
    title: str | None = None

    @field_validator("record_id")
    @classmethod
    def validate_record_id(cls, value: str, info: Any) -> str:
        record_type = info.data.get("record_type")
        pattern = RECORD_ID_PATTERNS.get(record_type)
        if pattern is None:
            raise ValueError(f"unsupported related record type: {record_type}")
        return _validate_id(value, pattern, "record_id")

    @field_validator("relationship_id")
    @classmethod
    def validate_relationship_id(cls, value: str | None) -> str | None:
        if value is not None:
            return _validate_id(value, RELATIONSHIP_ID_PATTERN, "relationship_id")
        return value


# TODO: Confirm the where-used payload shape with its API consumer.
class WhereUsedOut(ReadModel):
    item_revision_id: str
    parents: list[ItemRevisionOut]
    bom_paths: list[list[BOMLineOut]]

    @field_validator("item_revision_id")
    @classmethod
    def validate_item_revision_id(cls, value: str) -> str:
        return _validate_id(value, ITEM_REVISION_ID_PATTERN, "item_revision_id")

    @model_validator(mode="after")
    def validate_paths(self) -> WhereUsedOut:
        for path in self.bom_paths:
            if not path or path[-1].child_item_revision_id != self.item_revision_id:
                raise ValueError("each where-used BOM path must terminate at item_revision_id")
        return self
