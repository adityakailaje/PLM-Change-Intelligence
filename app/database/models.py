"""SQLAlchemy models for the E-CIA logical data dictionary."""

from __future__ import annotations

import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class LifecycleState(str, enum.Enum):
    IN_WORK = "InWork"
    IN_REVIEW = "InReview"
    RELEASED = "Released"
    SUPERSEDED = "Superseded"
    OBSOLETE = "Obsolete"


class RelationshipType(str, enum.Enum):
    DESCRIBED_BY = "described_by"
    SPECIFIED_BY = "specified_by"
    MANUFACTURED_BY = "manufactured_by"
    INSPECTED_BY = "inspected_by"
    VALIDATED_BY = "validated_by"
    INSTRUCTED_BY = "instructed_by"
    PURCHASED_PER = "purchased_per"
    CERTIFIED_BY = "certified_by"
    SUPPLIED_BY = "supplied_by"


class Provenance(str, enum.Enum):
    STORED = "stored"
    DERIVED = "derived"
    RULE = "rule"


class ECRStatus(str, enum.Enum):
    DRAFT = "Draft"
    SUBMITTED = "Submitted"
    NEEDS_CLARIFICATION = "NeedsClarification"
    IN_ANALYSIS = "InAnalysis"
    REJECTED = "Rejected"
    CONVERTED_TO_ECO = "ConvertedToECO"


class ECOStatus(str, enum.Enum):
    DRAFT = "Draft"
    IN_REVIEW = "InReview"
    REWORK_REQUESTED = "ReworkRequested"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    IMPLEMENTED = "Implemented"
    CLOSED = "Closed"


class ItemCategory(str, enum.Enum):
    COMPONENT = "component"
    ASSEMBLY = "assembly"


class DocumentType(str, enum.Enum):
    CAD = "CAD"
    DRW = "DRW"
    SPEC = "SPEC"
    PP = "PP"
    IP = "IP"
    FEA = "FEA"
    WI = "WI"
    PS = "PS"
    CERT = "CERT"
    SUP = "SUP"


class LinkBasis(str, enum.Enum):
    DIRECT = "direct"
    DERIVED = "derived"
    CONDITIONAL = "conditional"


class RevisionNeed(str, enum.Enum):
    CONFIRMED = "confirmed"
    REVIEW_REQUIRED = "review_required"


class ReviewFunction(str, enum.Enum):
    DESIGN = "design"
    MANUFACTURING = "manufacturing"
    QUALITY = "quality"
    PROCUREMENT_SUPPLIER = "procurement_supplier"


class EvidenceStatus(str, enum.Enum):
    VERIFIED_STRUCTURED_LINK = "verified_structured_link"
    RETRIEVED_DOCUMENT_EVIDENCE = "retrieved_document_evidence"
    RULE_GENERATED = "rule_generated"
    UNVERIFIED_HYPOTHESIS = "unverified_hypothesis"


class ReviewerStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    NEEDS_REWORK = "needs_rework"


class WorkflowFunction(str, enum.Enum):
    DESIGN = "design"
    MANUFACTURING = "manufacturing"
    QUALITY = "quality"
    PROCUREMENT_SUPPLIER = "procurement_supplier"
    COORDINATION = "coordination"


class WorkflowTaskStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


class ApprovalDecision(str, enum.Enum):
    APPROVE = "approve"
    REJECT = "reject"
    REQUEST_REWORK = "request_rework"


class SupplierApprovalStatus(str, enum.Enum):
    APPROVED = "Approved"
    UNDER_EVALUATION = "UnderEvaluation"
    REJECTED = "Rejected"


class CorrelationType(str, enum.Enum):
    ECR = "ECR"
    ECO = "ECO"
    WORKFLOW_TASK = "WorkflowTask"


class EntityType(str, enum.Enum):
    ITEM = "Item"
    ITEM_REVISION = "ItemRevision"
    BOM_LINE = "BOMLine"
    DOCUMENT = "Document"
    DOCUMENT_REVISION = "DocumentRevision"
    RELATIONSHIP = "Relationship"
    SUPPLIER = "Supplier"
    ECR = "ECR"
    IMPACT_FINDING = "ImpactFinding"
    ECO = "ECO"
    WORKFLOW_TASK = "WorkflowTask"
    APPROVAL = "Approval"
    USER_ROLE = "UserRole"
    AUDIT_EVENT = "AuditEvent"
    PRODUCT_CONFIGURATION = "ProductConfiguration"
    CONFIGURATION_ITEM = "ConfigurationItem"
    SUPPLIER_PART = "SupplierPart"


def _enum(enum_class: type[enum.Enum], name: str) -> SAEnum:
    return SAEnum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda members: [member.value for member in members],
    )


def _id_check(column: str, pattern: str, name: str) -> CheckConstraint:
    return CheckConstraint(
        f"{column} IS NULL OR {column} REGEXP '{pattern}'",
        name=name,
    )


def _non_empty_check(column: str, name: str) -> CheckConstraint:
    return CheckConstraint(f"length(trim({column})) > 0", name=name)


ITEM_ID = r"^[A-Z]+(-[A-Z]+)*-[0-9]{3}$"
ITEM_REVISION_ID = r"^([A-Z]+(-[A-Z]+)*-[0-9]{3})\.([A-Z]+)$"
DOCUMENT_ID = (
    r"^(CAD|DRW|SPEC|PP|IP|FEA|WI|PS|CERT|SUP)-[A-Z]+(-[A-Z]+)*-[0-9]{3}$"
)
DOCUMENT_REVISION_ID = (
    r"^((CAD|DRW|SPEC|PP|IP|FEA|WI|PS|CERT|SUP)-[A-Z]+(-[A-Z]+)*-[0-9]{3})\.([A-Z]+)$"
)
SUPPLIER_ID = r"^VND-[0-9]{3}$"
USER_ID = r"^u_[a-z0-9_]+$"
ROLE_ID = r"^role_[a-z0-9_]+$"


class Item(Base):
    __tablename__ = "item"
    __table_args__ = (
        _id_check("item_id", ITEM_ID, "ck_item_id_format"),
        _non_empty_check("name", "ck_item_name_non_empty"),
    )

    item_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[ItemCategory] = mapped_column(_enum(ItemCategory, "item_category"), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    unit: Mapped[str | None] = mapped_column(String)
    owner_function: Mapped[str] = mapped_column(String, nullable=False)


class ItemRevision(Base):
    __tablename__ = "item_revision"
    __table_args__ = (
        UniqueConstraint("item_id", "revision_code", name="uq_item_revision_item_code"),
        CheckConstraint(
            "effectivity_end IS NULL OR effectivity_start IS NULL "
            "OR effectivity_end > effectivity_start",
            name="ck_item_revision_effectivity",
        ),
        CheckConstraint(
            "(lifecycle_state != 'Released') OR released_at IS NOT NULL",
            name="ck_item_revision_released_at",
        ),
        CheckConstraint(
            "item_revision_id = item_id || '.' || revision_code",
            name="ck_item_revision_composed_id",
        ),
        _id_check("item_revision_id", ITEM_REVISION_ID, "ck_item_revision_id_format"),
        _id_check("item_id", ITEM_ID, "ck_item_revision_item_id_format"),
        _id_check("revision_code", r"^[A-Z]+$", "ck_item_revision_code_format"),
    )

    item_revision_id: Mapped[str] = mapped_column(String, primary_key=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("item.item_id"), nullable=False)
    revision_code: Mapped[str] = mapped_column(String, nullable=False)
    lifecycle_state: Mapped[LifecycleState] = mapped_column(
        _enum(LifecycleState, "lifecycle_state"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    effectivity_start: Mapped[date | None] = mapped_column(Date)
    effectivity_end: Mapped[date | None] = mapped_column(Date)


class BOMLine(Base):
    __tablename__ = "bom_line"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_bom_line_quantity_positive"),
        CheckConstraint(
            "effectivity_end IS NULL OR effectivity_start IS NULL "
            "OR effectivity_end > effectivity_start",
            name="ck_bom_line_effectivity",
        ),
        _id_check("bom_line_id", r"^BOM-[0-9]{3}$", "ck_bom_line_id_format"),
        _id_check("parent_item_revision_id", ITEM_REVISION_ID, "ck_bom_parent_id_format"),
        _id_check("child_item_revision_id", ITEM_REVISION_ID, "ck_bom_child_id_format"),
        Index("ix_bom_line_parent_item_revision_id", "parent_item_revision_id"),
        Index("ix_bom_line_child_item_revision_id", "child_item_revision_id"),
    )

    bom_line_id: Mapped[str] = mapped_column(String, primary_key=True)
    parent_item_revision_id: Mapped[str] = mapped_column(
        ForeignKey("item_revision.item_revision_id"), nullable=False
    )
    child_item_revision_id: Mapped[str] = mapped_column(
        ForeignKey("item_revision.item_revision_id"), nullable=False
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    find_number: Mapped[str | None] = mapped_column(String)
    effectivity_start: Mapped[date | None] = mapped_column(Date)
    effectivity_end: Mapped[date | None] = mapped_column(Date)


class Document(Base):
    __tablename__ = "document"
    __table_args__ = (
        _id_check("document_id", DOCUMENT_ID, "ck_document_id_format"),
        _non_empty_check("title", "ck_document_title_non_empty"),
        CheckConstraint(
            "substr(document_id, 1, length(document_type)) = document_type",
            name="ck_document_type_id_prefix",
        ),
    )

    document_id: Mapped[str] = mapped_column(String, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    document_type: Mapped[DocumentType] = mapped_column(
        _enum(DocumentType, "document_type"), nullable=False
    )
    owner_function: Mapped[str] = mapped_column(String, nullable=False)
    controlled_flag: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("1")
    )


class DocumentRevision(Base):
    __tablename__ = "document_revision"
    __table_args__ = (
        UniqueConstraint("document_id", "revision_code", name="uq_document_revision_document_code"),
        CheckConstraint(
            "document_revision_id = document_id || '.' || revision_code",
            name="ck_document_revision_composed_id",
        ),
        _id_check(
            "document_revision_id", DOCUMENT_REVISION_ID, "ck_document_revision_id_format"
        ),
        _id_check("document_id", DOCUMENT_ID, "ck_document_revision_document_id_format"),
        _id_check("revision_code", r"^[A-Z]+$", "ck_document_revision_code_format"),
    )

    document_revision_id: Mapped[str] = mapped_column(String, primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.document_id"), nullable=False)
    revision_code: Mapped[str] = mapped_column(String, nullable=False)
    lifecycle_state: Mapped[LifecycleState] = mapped_column(
        _enum(LifecycleState, "document_lifecycle_state"), nullable=False
    )
    file_uri: Mapped[str | None] = mapped_column(Text)
    checksum: Mapped[str | None] = mapped_column(String)
    issue_date: Mapped[date | None] = mapped_column(Date)


class Relationship(Base):
    __tablename__ = "relationship"
    __table_args__ = (
        CheckConstraint(
            "(source_item_revision_id IS NOT NULL) + "
            "(source_document_revision_id IS NOT NULL) = 1",
            name="ck_relationship_exactly_one_source",
        ),
        CheckConstraint(
            "(target_document_revision_id IS NOT NULL) + "
            "(target_supplier_id IS NOT NULL) = 1",
            name="ck_relationship_exactly_one_target",
        ),
        CheckConstraint(
            "("
            "relationship_type IN ('described_by','specified_by','manufactured_by',"
            "'inspected_by','validated_by','instructed_by','purchased_per','certified_by') "
            "AND source_item_revision_id IS NOT NULL "
            "AND source_document_revision_id IS NULL "
            "AND target_document_revision_id IS NOT NULL "
            "AND target_supplier_id IS NULL"
            ") OR ("
            "relationship_type = 'supplied_by' "
            "AND source_item_revision_id IS NULL "
            "AND source_document_revision_id IS NOT NULL "
            "AND target_document_revision_id IS NULL "
            "AND target_supplier_id IS NOT NULL"
            ")",
            name="ck_relationship_type_endpoints",
        ),
        CheckConstraint(
            "("
            "relationship_type = 'described_by' AND "
            "(target_document_revision_id GLOB 'CAD-*' OR target_document_revision_id GLOB 'DRW-*')"
            ") OR (relationship_type = 'specified_by' AND target_document_revision_id GLOB 'SPEC-*') "
            "OR (relationship_type = 'manufactured_by' AND target_document_revision_id GLOB 'PP-*') "
            "OR (relationship_type = 'inspected_by' AND target_document_revision_id GLOB 'IP-*') "
            "OR (relationship_type = 'validated_by' AND target_document_revision_id GLOB 'FEA-*') "
            "OR (relationship_type = 'instructed_by' AND target_document_revision_id GLOB 'WI-*') "
            "OR (relationship_type = 'purchased_per' AND target_document_revision_id GLOB 'PS-*') "
            "OR (relationship_type = 'certified_by' AND target_document_revision_id GLOB 'CERT-*') "
            "OR (relationship_type = 'supplied_by' AND source_document_revision_id GLOB 'SUP-*')",
            name="ck_relationship_type_document_prefix",
        ),
        _id_check("relationship_id", r"^REL-[0-9]{3}$", "ck_relationship_id_format"),
        _id_check(
            "source_item_revision_id",
            ITEM_REVISION_ID,
            "ck_relationship_source_item_revision_format",
        ),
        _id_check(
            "source_document_revision_id",
            DOCUMENT_REVISION_ID,
            "ck_relationship_source_document_revision_format",
        ),
        _id_check(
            "target_document_revision_id",
            DOCUMENT_REVISION_ID,
            "ck_relationship_target_document_revision_format",
        ),
        _id_check("target_supplier_id", SUPPLIER_ID, "ck_relationship_target_supplier_format"),
        Index("ix_relationship_source_item_revision_id", "source_item_revision_id"),
        Index("ix_relationship_source_document_revision_id", "source_document_revision_id"),
        Index("ix_relationship_target_document_revision_id", "target_document_revision_id"),
        Index("ix_relationship_target_supplier_id", "target_supplier_id"),
    )

    relationship_id: Mapped[str] = mapped_column(String, primary_key=True)
    source_item_revision_id: Mapped[str | None] = mapped_column(
        ForeignKey("item_revision.item_revision_id")
    )
    source_document_revision_id: Mapped[str | None] = mapped_column(
        ForeignKey("document_revision.document_revision_id")
    )
    target_document_revision_id: Mapped[str | None] = mapped_column(
        ForeignKey("document_revision.document_revision_id")
    )
    target_supplier_id: Mapped[str | None] = mapped_column(ForeignKey("supplier.supplier_id"))
    relationship_type: Mapped[RelationshipType] = mapped_column(
        _enum(RelationshipType, "relationship_type"), nullable=False
    )
    provenance: Mapped[Provenance] = mapped_column(
        _enum(Provenance, "relationship_provenance"), nullable=False
    )


class Supplier(Base):
    __tablename__ = "supplier"
    __table_args__ = (
        _id_check("supplier_id", SUPPLIER_ID, "ck_supplier_id_format"),
        _non_empty_check("name", "ck_supplier_name_non_empty"),
    )

    supplier_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    approval_status: Mapped[str] = mapped_column(String, nullable=False)
    commodity: Mapped[str | None] = mapped_column(String)
    site: Mapped[str | None] = mapped_column(String)


class UserRole(Base):
    __tablename__ = "user_role"
    __table_args__ = (
        _id_check("user_id", USER_ID, "ck_user_role_user_id_format"),
        _id_check("role_id", ROLE_ID, "ck_user_role_role_id_format"),
    )

    user_id: Mapped[str] = mapped_column(String, primary_key=True)
    role_id: Mapped[str] = mapped_column(String, nullable=False)


class ECR(Base):
    __tablename__ = "ecr"
    __table_args__ = (
        CheckConstraint(
            "effectivity_end IS NULL OR effectivity_start IS NULL "
            "OR effectivity_end > effectivity_start",
            name="ck_ecr_effectivity",
        ),
        _id_check("ecr_id", r"^ECR-[0-9]{3}$", "ck_ecr_id_format"),
        _id_check("target_item_id", ITEM_ID, "ck_ecr_target_item_id_format"),
    )

    ecr_id: Mapped[str] = mapped_column(String, primary_key=True)
    requester_id: Mapped[str] = mapped_column(ForeignKey("user_role.user_id"), nullable=False)
    target_item_id: Mapped[str | None] = mapped_column(ForeignKey("item.item_id"))
    change_type: Mapped[str] = mapped_column(String, nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text)
    proposed_value: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    effectivity_start: Mapped[date | None] = mapped_column(Date)
    effectivity_end: Mapped[date | None] = mapped_column(Date)
    status: Mapped[ECRStatus] = mapped_column(_enum(ECRStatus, "ecr_status"), nullable=False)


class ImpactFinding(Base):
    __tablename__ = "impact_finding"
    __table_args__ = (
        _id_check(
            "finding_id",
            r"^ECR-[0-9]{3}-F[0-9]{3}$",
            "ck_impact_finding_id_format",
        ),
        _non_empty_check("rationale", "ck_impact_finding_rationale_non_empty"),
    )

    finding_id: Mapped[str] = mapped_column(String, primary_key=True)
    ecr_id: Mapped[str] = mapped_column(ForeignKey("ecr.ecr_id"), nullable=False)
    target_record_type: Mapped[EntityType] = mapped_column(
        _enum(EntityType, "impact_finding_target_record_type"), nullable=False
    )
    target_record_id: Mapped[str] = mapped_column(String, nullable=False)
    link_basis: Mapped[LinkBasis] = mapped_column(_enum(LinkBasis, "link_basis"), nullable=False)
    revision_need: Mapped[RevisionNeed] = mapped_column(
        _enum(RevisionNeed, "revision_need"), nullable=False
    )
    reviewer_function: Mapped[ReviewFunction] = mapped_column(
        _enum(ReviewFunction, "review_function"), nullable=False
    )
    relationship_path: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    evidence_status: Mapped[EvidenceStatus] = mapped_column(
        _enum(EvidenceStatus, "evidence_status"), nullable=False
    )
    reviewer_status: Mapped[ReviewerStatus] = mapped_column(
        _enum(ReviewerStatus, "reviewer_status"), nullable=False
    )


class ECO(Base):
    __tablename__ = "eco"
    __table_args__ = (
        CheckConstraint(
            "proposed_effectivity_end IS NULL OR proposed_effectivity_start IS NULL "
            "OR proposed_effectivity_end > proposed_effectivity_start",
            name="ck_eco_effectivity",
        ),
        CheckConstraint(
            "status NOT IN ('Approved', 'Implemented', 'Closed') OR approved_at IS NOT NULL",
            name="ck_eco_approved_at",
        ),
        _id_check("eco_id", r"^ECO-[0-9]{3}$", "ck_eco_id_format"),
    )

    eco_id: Mapped[str] = mapped_column(String, primary_key=True)
    ecr_id: Mapped[str] = mapped_column(ForeignKey("ecr.ecr_id"), nullable=False)
    status: Mapped[ECOStatus] = mapped_column(_enum(ECOStatus, "eco_status"), nullable=False)
    proposed_effectivity_start: Mapped[date | None] = mapped_column(Date)
    proposed_effectivity_end: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WorkflowTask(Base):
    __tablename__ = "workflow_task"
    __table_args__ = (
        _id_check("task_id", r"^TASK-[0-9]{3}$", "ck_workflow_task_id_format"),
        _id_check("assignee_role", ROLE_ID, "ck_workflow_task_assignee_role_format"),
    )

    task_id: Mapped[str] = mapped_column(String, primary_key=True)
    eco_id: Mapped[str] = mapped_column(ForeignKey("eco.eco_id"), nullable=False)
    function: Mapped[WorkflowFunction] = mapped_column(
        _enum(WorkflowFunction, "workflow_function"), nullable=False
    )
    assignee_role: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[WorkflowTaskStatus] = mapped_column(
        _enum(WorkflowTaskStatus, "workflow_task_status"), nullable=False
    )
    due_date: Mapped[date | None] = mapped_column(Date)


class Approval(Base):
    __tablename__ = "approval"
    __table_args__ = (
        _id_check("approval_id", r"^APR-[0-9]{3}$", "ck_approval_id_format"),
    )

    approval_id: Mapped[str] = mapped_column(String, primary_key=True)
    eco_id: Mapped[str] = mapped_column(ForeignKey("eco.eco_id"), nullable=False)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("user_role.user_id"), nullable=False)
    function: Mapped[ReviewFunction] = mapped_column(
        _enum(ReviewFunction, "approval_function"), nullable=False
    )
    decision: Mapped[ApprovalDecision] = mapped_column(
        _enum(ApprovalDecision, "approval_decision"), nullable=False
    )
    comments: Mapped[str | None] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_event"
    __table_args__ = (
        _id_check("event_id", r"^AUD-[0-9]{3}$", "ck_audit_event_id_format"),
    )

    event_id: Mapped[str] = mapped_column(String, primary_key=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey("user_role.user_id"), nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    entity_type: Mapped[EntityType] = mapped_column(
        _enum(EntityType, "audit_event_entity_type"), nullable=False
    )
    entity_id: Mapped[str] = mapped_column(String, nullable=False)
    before_state: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    after_state: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    correlation_type: Mapped[CorrelationType] = mapped_column(
        _enum(CorrelationType, "correlation_type"), nullable=False
    )
    correlation_id: Mapped[str] = mapped_column(String, nullable=False)


class ProductConfiguration(Base):
    __tablename__ = "product_configuration"
    __table_args__ = (
        CheckConstraint(
            "effectivity_end IS NULL OR effectivity_start IS NULL "
            "OR effectivity_end > effectivity_start",
            name="ck_product_configuration_effectivity",
        ),
        _id_check("config_id", r"^CFG-[A-Z0-9]+-[0-9]{3}$", "ck_product_configuration_id_format"),
        _non_empty_check("name", "ck_product_configuration_name_non_empty"),
        _id_check(
            "top_item_revision_id",
            ITEM_REVISION_ID,
            "ck_product_configuration_top_revision_format",
        ),
    )

    config_id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    top_item_revision_id: Mapped[str] = mapped_column(
        ForeignKey("item_revision.item_revision_id"), nullable=False
    )
    effectivity_start: Mapped[date | None] = mapped_column(Date)
    effectivity_end: Mapped[date | None] = mapped_column(Date)


class ConfigurationItem(Base):
    __tablename__ = "configuration_item"
    __table_args__ = (
        _id_check("config_id", r"^CFG-[A-Z0-9]+-[0-9]{3}$", "ck_configuration_item_config_id_format"),
        _id_check(
            "item_revision_id",
            ITEM_REVISION_ID,
            "ck_configuration_item_revision_id_format",
        ),
    )

    config_id: Mapped[str] = mapped_column(
        ForeignKey("product_configuration.config_id"), primary_key=True
    )
    item_revision_id: Mapped[str] = mapped_column(
        ForeignKey("item_revision.item_revision_id"), primary_key=True
    )


class SupplierPart(Base):
    __tablename__ = "supplier_part"
    __table_args__ = (
        CheckConstraint(
            "valid_to IS NULL OR valid_to > valid_from", name="ck_supplier_part_validity"
        ),
        _id_check("supplier_id", SUPPLIER_ID, "ck_supplier_part_supplier_id_format"),
        _id_check("item_id", ITEM_ID, "ck_supplier_part_item_id_format"),
    )

    supplier_id: Mapped[str] = mapped_column(ForeignKey("supplier.supplier_id"), primary_key=True)
    item_id: Mapped[str] = mapped_column(ForeignKey("item.item_id"), primary_key=True)
    approval_status: Mapped[SupplierApprovalStatus] = mapped_column(
        _enum(SupplierApprovalStatus, "supplier_approval_status"), nullable=False
    )
    valid_from: Mapped[date] = mapped_column(Date, primary_key=True)
    valid_to: Mapped[date | None] = mapped_column(Date)
