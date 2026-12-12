"""Pydantic models for deterministic engineering-change impact analysis."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.plm import (
    DOCUMENT_ID_PATTERN,
    DOCUMENT_REVISION_ID_PATTERN,
    ECR_ID_PATTERN,
    FINDING_ID_PATTERN,
    ITEM_ID_PATTERN,
    ITEM_REVISION_ID_PATTERN,
    SUPPLIER_ID_PATTERN,
)

ChangeType = Literal["dimension_change", "material_change", "supplier_change"]
LinkBasis = Literal["direct", "derived", "conditional"]
RevisionNeed = Literal["confirmed", "review_required"]
EvidenceStatus = Literal[
    "verified_structured_link",
    "rule_generated",
    "retrieved_document_evidence",
    "unverified_hypothesis",
]
ReviewerFunction = Literal[
    "design", "manufacturing", "quality", "procurement_supplier"
]
TargetKind = Literal[
    "item",
    "item_revision",
    "document",
    "document_revision",
    "supplier",
    "configuration",
]


class ImpactModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ChangeInput(ImpactModel):
    ecr_id: str
    target_item_revision_id: str
    change_type: ChangeType
    current_value: str | None = None
    proposed_value: str | None = None
    proposed_record_references: list[str] = Field(default_factory=list)

    @field_validator("ecr_id")
    @classmethod
    def validate_ecr_id(cls, value: str) -> str:
        if not re.fullmatch(ECR_ID_PATTERN, value):
            raise ValueError("ecr_id does not match the data-dictionary ID format")
        return value

    @field_validator("target_item_revision_id")
    @classmethod
    def validate_target_id(cls, value: str) -> str:
        if not re.fullmatch(ITEM_REVISION_ID_PATTERN, value):
            raise ValueError(
                "target_item_revision_id must be an item-revision ID"
            )
        return value


class PathStep(ImpactModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    node: str
    etype: str
    edge_key: str


class ImpactFinding(ImpactModel):
    finding_id: str
    ecr_id: str
    target_id: str
    target_kind: TargetKind
    link_basis: LinkBasis
    revision_need: RevisionNeed
    evidence_status: EvidenceStatus
    reviewer_function: ReviewerFunction
    paths: list[list[PathStep]] = Field(min_length=1)
    rationale: str
    evidence_refs: list[str]
    policy_rule: str | None = None
    reviewer_status: Literal["pending"] = "pending"
    narrative: str | None = None

    @field_validator("finding_id")
    @classmethod
    def validate_finding_id(cls, value: str) -> str:
        if not re.fullmatch(FINDING_ID_PATTERN, value):
            raise ValueError("finding_id must be scoped to its ECR")
        return value

    @field_validator("ecr_id")
    @classmethod
    def validate_ecr_id(cls, value: str) -> str:
        if not re.fullmatch(ECR_ID_PATTERN, value):
            raise ValueError("ecr_id does not match the data-dictionary ID format")
        return value

    @field_validator("target_id")
    @classmethod
    def validate_target_id(cls, value: str) -> str:
        patterns = (
            ITEM_ID_PATTERN,
            ITEM_REVISION_ID_PATTERN,
            DOCUMENT_ID_PATTERN,
            DOCUMENT_REVISION_ID_PATTERN,
            SUPPLIER_ID_PATTERN,
            r"^CFG-[A-Z0-9]+-\d{3}$",
        )
        if not any(re.fullmatch(pattern, value) for pattern in patterns):
            raise ValueError("target_id does not match a supported record ID format")
        return value

    @field_validator("rationale")
    @classmethod
    def validate_rationale(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("rationale must not be empty")
        return value

    @model_validator(mode="after")
    def validate_finding_consistency(self) -> ImpactFinding:
        if not self.finding_id.startswith(f"{self.ecr_id}-F"):
            raise ValueError("finding_id must be scoped to its ecr_id")
        kind_patterns = {
            "item": ITEM_ID_PATTERN,
            "item_revision": ITEM_REVISION_ID_PATTERN,
            "document": DOCUMENT_ID_PATTERN,
            "document_revision": DOCUMENT_REVISION_ID_PATTERN,
            "supplier": SUPPLIER_ID_PATTERN,
            "configuration": r"^CFG-[A-Z0-9]+-\d{3}$",
        }
        if not re.fullmatch(kind_patterns[self.target_kind], self.target_id):
            raise ValueError("target_id does not match target_kind")
        if any(not path for path in self.paths):
            raise ValueError("each impact finding path must contain at least one step")
        return self


class ImpactReport(ImpactModel):
    findings: list[ImpactFinding]
    snapshot_hash: str
    as_of: date
    policy_hash: str
    unresolved_ids: list[str]

    @field_validator("snapshot_hash", "policy_hash")
    @classmethod
    def validate_hash(cls, value: str) -> str:
        if not re.fullmatch(r"[a-f0-9]{64}", value):
            raise ValueError("hash must be a lowercase SHA-256 digest")
        return value

    @field_validator("unresolved_ids")
    @classmethod
    def sort_unresolved_ids(cls, values: list[str]) -> list[str]:
        return sorted(set(values))

    @model_validator(mode="after")
    def validate_unique_findings(self) -> ImpactReport:
        finding_ids = [finding.finding_id for finding in self.findings]
        target_ids = [finding.target_id for finding in self.findings]
        if len(finding_ids) != len(set(finding_ids)):
            raise ValueError("finding IDs must be unique within an impact report")
        if len(target_ids) != len(set(target_ids)):
            raise ValueError("an impact report must contain one finding per target")
        return self
