"""Typed loading and hashing for impact-classification policy."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.impact import ChangeType, ReviewerFunction, RevisionNeed
from app.schemas.snapshot import RelationshipTypeValue

DEFAULT_POLICY_PATH = Path("data/config/impact_policy.yaml")
DocumentFamily = Literal["CAD", "DRW", "SPEC", "PP", "IP", "FEA", "WI", "PS", "CERT", "SUP"]


class PolicyModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DirectRule(PolicyModel):
    revision_need: RevisionNeed
    reviewer: ReviewerFunction
    rationale: str = Field(min_length=1)


class WhereUsedRule(PolicyModel):
    enabled: bool | None = None
    revision_need: RevisionNeed
    reviewer: ReviewerFunction
    configuration_reviewer: ReviewerFunction | None = None
    rationale: str = Field(min_length=1)


class DocumentChainRule(PolicyModel):
    enabled: bool = True
    max_hops: int = Field(ge=1, le=10)
    relationship_types: list[RelationshipTypeValue]
    revision_need: RevisionNeed
    reviewer: ReviewerFunction
    rationale: str = Field(min_length=1)


class DerivedRules(PolicyModel):
    where_used: WhereUsedRule
    document_chain: DocumentChainRule


class ConditionalRule(PolicyModel):
    id: str
    kind: Literal["ancestor_document_family"]
    document_family: DocumentFamily
    reviewer: ReviewerFunction
    revision_need: RevisionNeed
    rationale: str = Field(min_length=1)


class AbsenceRule(PolicyModel):
    id: str
    kind: Literal["missing_document_family"]
    document_family: str = Field(min_length=1)
    target: Literal["change_target"]
    reviewer: ReviewerFunction
    revision_need: RevisionNeed
    rationale: str = Field(min_length=1)


class ChangeTypePolicy(PolicyModel):
    direct: dict[RelationshipTypeValue, DirectRule]
    supplier_part: DirectRule | None = None
    derived: DerivedRules
    conditional_rules: list[ConditionalRule] = Field(default_factory=list)
    absence_rules: list[AbsenceRule] = Field(default_factory=list)


class ImpactPolicy(PolicyModel):
    version: Literal[1]
    change_types: dict[str, ChangeTypePolicy]

    def for_change_type(self, change_type: ChangeType) -> ChangeTypePolicy:
        try:
            return self.change_types[change_type]
        except KeyError as error:
            raise ValueError(
                f"impact policy has no rules for change type {change_type!r}"
            ) from error

    @property
    def policy_hash(self) -> str:
        canonical = json.dumps(
            self.model_dump(mode="json", exclude_none=True),
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_impact_policy(path: Path = DEFAULT_POLICY_PATH) -> ImpactPolicy:
    with path.open(encoding="utf-8") as policy_file:
        raw_policy = yaml.safe_load(policy_file)
    policy = ImpactPolicy.model_validate(raw_policy)
    allowed_change_types = {"dimension_change", "material_change", "supplier_change"}
    unknown_types = sorted(set(policy.change_types) - allowed_change_types)
    if unknown_types:
        raise ValueError(f"unknown change types in impact policy: {unknown_types}")
    return policy
