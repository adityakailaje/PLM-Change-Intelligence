"""Pydantic input models for manually authored clean-seed CSV records."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationInfo,
    field_validator,
    model_validator,
)

from app.schemas.plm import (
    DOCUMENT_ID_PATTERN,
    DOCUMENT_REVISION_ID_PATTERN,
    ITEM_ID_PATTERN,
    ITEM_REVISION_ID_PATTERN,
    ROLE_ID_PATTERN,
    SUPPLIER_ID_PATTERN,
    USER_ID_PATTERN,
)


class SeedRow(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def blank_csv_cells_are_null(cls, value: object) -> object:
        if value == "":
            return None
        return value


class ItemSeed(SeedRow):
    item_id: str
    name: str
    category: Literal["component", "assembly"]
    description: str | None = None
    unit: str | None = None
    owner_function: str

    @field_validator("item_id")
    @classmethod
    def validate_item_id(cls, value: str) -> str:
        return _validate(value, ITEM_ID_PATTERN, "item_id")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value:
            raise ValueError("name must not be empty")
        return value


class ItemRevisionSeed(SeedRow):
    item_revision_id: str
    item_id: str
    revision_code: str
    lifecycle_state: Literal["InWork", "InReview", "Released", "Superseded", "Obsolete"]
    created_at: datetime
    released_at: datetime | None = None
    effectivity_start: date | None = None
    effectivity_end: date | None = None

    @field_validator("item_revision_id")
    @classmethod
    def validate_revision_id(cls, value: str) -> str:
        return _validate(value, ITEM_REVISION_ID_PATTERN, "item_revision_id")

    @field_validator("item_id")
    @classmethod
    def validate_item_id(cls, value: str) -> str:
        return _validate(value, ITEM_ID_PATTERN, "item_id")

    @field_validator("revision_code")
    @classmethod
    def validate_revision_code(cls, value: str) -> str:
        return _validate(value, r"^[A-Z]+$", "revision_code")

    @field_validator("created_at", "released_at")
    @classmethod
    def validate_utc_timestamps(cls, value: datetime | None) -> datetime | None:
        if value is not None and (
            value.utcoffset() is None or value.utcoffset().total_seconds() != 0
        ):
            raise ValueError("timestamps must include UTC timezone information")
        return value

    @field_validator("effectivity_end")
    @classmethod
    def validate_effectivity_range(cls, value: date | None, info: ValidationInfo) -> date | None:
        start = info.data.get("effectivity_start")
        if value is not None and start is not None and value <= start:
            raise ValueError("effectivity_end must be later than effectivity_start")
        return value

    @model_validator(mode="after")
    def validate_composed_id(self) -> ItemRevisionSeed:
        if self.item_revision_id != f"{self.item_id}.{self.revision_code}":
            raise ValueError("item_revision_id must combine item_id and revision_code")
        return self


class BOMLineSeed(SeedRow):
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
        return _validate(value, r"^BOM-\d{3}$", "bom_line_id")

    @field_validator("parent_item_revision_id", "child_item_revision_id")
    @classmethod
    def validate_revision_ids(cls, value: str, info: ValidationInfo) -> str:
        return _validate(value, ITEM_REVISION_ID_PATTERN, info.field_name)

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, value: Decimal) -> Decimal:
        if value <= 0:
            raise ValueError("quantity must be greater than zero")
        return value

    @field_validator("effectivity_end")
    @classmethod
    def validate_effectivity_range(cls, value: date | None, info: ValidationInfo) -> date | None:
        start = info.data.get("effectivity_start")
        if value is not None and start is not None and value <= start:
            raise ValueError("effectivity_end must be later than effectivity_start")
        return value


class DocumentSeed(SeedRow):
    document_id: str
    title: str
    document_type: Literal["CAD", "DRW", "SPEC", "PP", "IP", "FEA", "WI", "PS", "CERT", "SUP"]
    owner_function: str
    controlled_flag: bool = True

    @field_validator("document_id")
    @classmethod
    def validate_document_id(cls, value: str) -> str:
        return _validate(value, DOCUMENT_ID_PATTERN, "document_id")

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        if not value:
            raise ValueError("title must not be empty")
        return value

    @model_validator(mode="after")
    def validate_document_prefix(self) -> DocumentSeed:
        if not self.document_id.startswith(f"{self.document_type}-"):
            raise ValueError("document_type must match the document_id prefix")
        return self


class DocumentRevisionSeed(SeedRow):
    document_revision_id: str
    document_id: str
    revision_code: str
    lifecycle_state: Literal["InWork", "InReview", "Released", "Superseded", "Obsolete"]
    file_uri: str | None = None
    checksum: str | None = None
    issue_date: date | None = None

    @field_validator("document_revision_id")
    @classmethod
    def validate_revision_id(cls, value: str) -> str:
        return _validate(value, DOCUMENT_REVISION_ID_PATTERN, "document_revision_id")

    @field_validator("document_id")
    @classmethod
    def validate_document_id(cls, value: str) -> str:
        return _validate(value, DOCUMENT_ID_PATTERN, "document_id")

    @field_validator("revision_code")
    @classmethod
    def validate_revision_code(cls, value: str) -> str:
        return _validate(value, r"^[A-Z]+$", "revision_code")

    @model_validator(mode="after")
    def validate_composed_id(self) -> DocumentRevisionSeed:
        if self.document_revision_id != f"{self.document_id}.{self.revision_code}":
            raise ValueError("document_revision_id must combine document_id and revision_code")
        return self


class RelationshipSeed(SeedRow):
    relationship_id: str
    source_item_revision_id: str | None = None
    source_document_revision_id: str | None = None
    target_document_revision_id: str | None = None
    target_supplier_id: str | None = None
    relationship_type: Literal[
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
    provenance: Literal["stored", "derived", "rule"]

    @field_validator("relationship_id")
    @classmethod
    def validate_relationship_id(cls, value: str) -> str:
        return _validate(value, r"^REL-\d{3}$", "relationship_id")

    @field_validator("source_item_revision_id")
    @classmethod
    def validate_source_item_id(cls, value: str | None) -> str | None:
        return _optional_id(value, ITEM_REVISION_ID_PATTERN, "source_item_revision_id")

    @field_validator("source_document_revision_id", "target_document_revision_id")
    @classmethod
    def validate_document_revision_ids(
        cls, value: str | None, info: ValidationInfo
    ) -> str | None:
        return _optional_id(value, DOCUMENT_REVISION_ID_PATTERN, info.field_name)

    @field_validator("target_supplier_id")
    @classmethod
    def validate_supplier_id(cls, value: str | None) -> str | None:
        return _optional_id(value, SUPPLIER_ID_PATTERN, "target_supplier_id")

    @model_validator(mode="after")
    def validate_endpoints(self) -> RelationshipSeed:
        if bool(self.source_item_revision_id) == bool(self.source_document_revision_id):
            raise ValueError("exactly one relationship source must be populated")
        if bool(self.target_document_revision_id) == bool(self.target_supplier_id):
            raise ValueError("exactly one relationship target must be populated")

        if self.relationship_type == "supplied_by":
            if self.source_document_revision_id is None or self.target_supplier_id is None:
                raise ValueError("supplied_by must link a supplier document revision to a supplier")
            if not self.source_document_revision_id.startswith("SUP-"):
                raise ValueError("supplied_by source document must use the SUP- prefix")
            return self

        if self.source_item_revision_id is None or self.target_document_revision_id is None:
            raise ValueError("document relationships must link an item revision to a document revision")
        required_prefixes = {
            "described_by": ("CAD-", "DRW-"),
            "specified_by": ("SPEC-",),
            "manufactured_by": ("PP-",),
            "inspected_by": ("IP-",),
            "validated_by": ("FEA-",),
            "instructed_by": ("WI-",),
            "purchased_per": ("PS-",),
            "certified_by": ("CERT-",),
        }
        if not self.target_document_revision_id.startswith(required_prefixes[self.relationship_type]):
            raise ValueError("target document prefix does not match relationship_type")
        return self


class SupplierSeed(SeedRow):
    supplier_id: str
    name: str
    approval_status: str
    commodity: str | None = None
    site: str | None = None

    @field_validator("supplier_id")
    @classmethod
    def validate_supplier_id(cls, value: str) -> str:
        return _validate(value, SUPPLIER_ID_PATTERN, "supplier_id")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value:
            raise ValueError("name must not be empty")
        return value


class SupplierPartSeed(SeedRow):
    supplier_id: str
    item_id: str
    approval_status: Literal["Approved", "UnderEvaluation", "Rejected"]
    valid_from: date
    valid_to: date | None = None

    @field_validator("supplier_id")
    @classmethod
    def validate_supplier_id(cls, value: str) -> str:
        return _validate(value, SUPPLIER_ID_PATTERN, "supplier_id")

    @field_validator("item_id")
    @classmethod
    def validate_item_id(cls, value: str) -> str:
        return _validate(value, ITEM_ID_PATTERN, "item_id")

    @field_validator("valid_to")
    @classmethod
    def validate_validity_range(cls, value: date | None, info: ValidationInfo) -> date | None:
        valid_from = info.data["valid_from"]
        if value is not None and value <= valid_from:
            raise ValueError("valid_to must be later than valid_from")
        return value


class ECRSeed(SeedRow):
    ecr_id: str
    requester_id: str
    target_item_id: str | None = None
    change_type: str
    old_value: str | None = None
    proposed_value: str | None = None
    reason: str | None = None
    effectivity_start: date | None = None
    effectivity_end: date | None = None
    status: Literal[
        "Draft",
        "Submitted",
        "NeedsClarification",
        "InAnalysis",
        "Rejected",
        "ConvertedToECO",
    ]

    @field_validator("ecr_id")
    @classmethod
    def validate_ecr_id(cls, value: str) -> str:
        return _validate(value, r"^ECR-\d{3}$", "ecr_id")

    @field_validator("requester_id")
    @classmethod
    def validate_requester_id(cls, value: str) -> str:
        return _validate(value, USER_ID_PATTERN, "requester_id")

    @field_validator("target_item_id")
    @classmethod
    def validate_target_item_id(cls, value: str | None) -> str | None:
        return _optional_id(value, ITEM_ID_PATTERN, "target_item_id")

    @field_validator("effectivity_end")
    @classmethod
    def validate_effectivity_range(cls, value: date | None, info: ValidationInfo) -> date | None:
        start = info.data.get("effectivity_start")
        if value is not None and start is not None and value <= start:
            raise ValueError("effectivity_end must be later than effectivity_start")
        return value


class ConfigurationSeed(SeedRow):
    config_id: str
    name: str
    top_item_revision_id: str
    effectivity_start: date | None = None
    effectivity_end: date | None = None

    @field_validator("config_id")
    @classmethod
    def validate_config_id(cls, value: str) -> str:
        return _validate(value, r"^CFG-[A-Z0-9]+-\d{3}$", "config_id")

    @field_validator("top_item_revision_id")
    @classmethod
    def validate_top_revision_id(cls, value: str) -> str:
        return _validate(value, ITEM_REVISION_ID_PATTERN, "top_item_revision_id")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value:
            raise ValueError("name must not be empty")
        return value

    @field_validator("effectivity_end")
    @classmethod
    def validate_effectivity_range(cls, value: date | None, info: ValidationInfo) -> date | None:
        start = info.data.get("effectivity_start")
        if value is not None and start is not None and value <= start:
            raise ValueError("effectivity_end must be later than effectivity_start")
        return value


class ConfigurationItemSeed(SeedRow):
    config_id: str
    item_revision_id: str

    @field_validator("config_id")
    @classmethod
    def validate_config_id(cls, value: str) -> str:
        return _validate(value, r"^CFG-[A-Z0-9]+-\d{3}$", "config_id")

    @field_validator("item_revision_id")
    @classmethod
    def validate_item_revision_id(cls, value: str) -> str:
        return _validate(value, ITEM_REVISION_ID_PATTERN, "item_revision_id")


class UserRoleSeed(SeedRow):
    user_id: str
    role_id: str

    @field_validator("user_id")
    @classmethod
    def validate_user_id(cls, value: str) -> str:
        return _validate(value, USER_ID_PATTERN, "user_id")

    @field_validator("role_id")
    @classmethod
    def validate_role_id(cls, value: str) -> str:
        return _validate(value, ROLE_ID_PATTERN, "role_id")


class RoleSeed(SeedRow):
    role_id: str

    @field_validator("role_id")
    @classmethod
    def validate_role_id(cls, value: str) -> str:
        return _validate(value, ROLE_ID_PATTERN, "role_id")


def _validate(value: str, pattern: str, field_name: str) -> str:
    if re.fullmatch(pattern, value) is None:
        raise ValueError(f"{field_name} does not match the data-dictionary ID format")
    return value


def _optional_id(value: str | None, pattern: str, field_name: str) -> str | None:
    if value is not None:
        return _validate(value, pattern, field_name)
    return value
