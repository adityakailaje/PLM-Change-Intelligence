"""SQLite-backed mock implementation of the vendor-neutral PLM adapter."""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.database.connection import SessionFactory
from app.database.models import (
    BOMLine,
    Document,
    DocumentRevision,
    Item,
    ItemRevision,
    LifecycleState,
    ProductConfiguration,
    Relationship,
    Supplier,
    SupplierPart,
)
from app.plm.adapter import PLMAdapter
from app.schemas.plm import (
    BOMLineOut,
    DocumentRevisionOut,
    ItemOut,
    ItemRevisionOut,
    RelatedRecordOut,
    WhereUsedOut,
)
from app.schemas.snapshot import (
    PLMSnapshot,
    SnapshotBOMLine,
    SnapshotConfiguration,
    SnapshotRelationship,
    SnapshotSupplier,
    SnapshotSupplierPart,
)

MAX_BOM_DEPTH = 32


class PLMRecordNotFound(LookupError):
    """A requested PLM record or effective revision does not exist."""


class CurrentRevisionConflictError(RuntimeError):
    """More than one released revision is effective for an item and date."""


class BOMCycleError(RuntimeError):
    """The requested BOM traversal encountered a cycle."""

    def __init__(self, cycle_path: list[str]) -> None:
        self.cycle_path = cycle_path
        super().__init__("BOM cycle detected: " + " -> ".join(cycle_path))


class BOMDepthLimitError(RuntimeError):
    """The requested BOM traversal exceeds the configured depth cap."""


class BOMReferenceError(RuntimeError):
    """A BOM line references an item revision that is not present."""

    def __init__(self, missing_revision_ids: list[str]) -> None:
        self.missing_revision_ids = missing_revision_ids
        super().__init__(
            "BOM references missing item revisions: " + ", ".join(missing_revision_ids)
        )


def _effective(start: date | None, end: date | None, as_of: date) -> bool:
    return (start is None or start <= as_of) and (end is None or as_of < end)


def _state_value(state: LifecycleState | str) -> str:
    return state.value if isinstance(state, LifecycleState) else state


class MockPLMAdapter(PLMAdapter):
    """Read-only PLM implementation backed by the local SQLAlchemy session factory."""

    def __init__(self, session_factory: sessionmaker[Session] = SessionFactory) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _as_of(as_of: date | None) -> date:
        return as_of if as_of is not None else date.today()

    def get_item(self, item_id: str) -> ItemOut:
        with self._session_factory() as session:
            item = session.get(Item, item_id)
            if item is None:
                raise PLMRecordNotFound(f"Item {item_id!r} was not found")
            return ItemOut.model_validate(item)

    def get_revision(
        self,
        item_id: str,
        revision_code: str | None = None,
        as_of: date | None = None,
    ) -> ItemRevisionOut:
        with self._session_factory() as session:
            if session.get(Item, item_id) is None:
                raise PLMRecordNotFound(f"Item {item_id!r} was not found")

            if revision_code is not None:
                revision = session.get(ItemRevision, f"{item_id}.{revision_code}")
                if revision is None:
                    raise PLMRecordNotFound(
                        f"Revision {item_id}.{revision_code} was not found"
                    )
                return ItemRevisionOut.model_validate(revision)

            effective_date = self._as_of(as_of)
            revisions = session.scalars(
                select(ItemRevision).where(ItemRevision.item_id == item_id)
            ).all()
            effective = [
                revision
                for revision in revisions
                if revision.lifecycle_state == LifecycleState.RELEASED
                and _effective(
                    revision.effectivity_start,
                    revision.effectivity_end,
                    effective_date,
                )
            ]
            if not effective:
                raise PLMRecordNotFound(
                    f"No released revision of {item_id!r} is effective on {effective_date}"
                )
            if len(effective) > 1:
                raise CurrentRevisionConflictError(
                    f"Multiple released revisions of {item_id!r} are effective "
                    f"on {effective_date}"
                )
            return ItemRevisionOut.model_validate(effective[0])

    def list_revisions(self, item_id: str) -> list[ItemRevisionOut]:
        with self._session_factory() as session:
            if session.get(Item, item_id) is None:
                raise PLMRecordNotFound(f"Item {item_id!r} was not found")
            revisions = session.scalars(
                select(ItemRevision)
                .where(ItemRevision.item_id == item_id)
                .order_by(ItemRevision.revision_code)
            ).all()
            return [ItemRevisionOut.model_validate(row) for row in revisions]

    def get_snapshot(self) -> PLMSnapshot:
        with self._session_factory() as session:
            item_revisions = session.scalars(
                select(ItemRevision).order_by(ItemRevision.item_revision_id)
            ).all()
            document_revisions = session.scalars(
                select(DocumentRevision).order_by(
                    DocumentRevision.document_revision_id
                )
            ).all()
            bom_lines = session.scalars(
                select(BOMLine).order_by(BOMLine.bom_line_id)
            ).all()
            relationships = session.scalars(
                select(Relationship).order_by(Relationship.relationship_id)
            ).all()
            suppliers = session.scalars(
                select(Supplier).order_by(Supplier.supplier_id)
            ).all()
            supplier_parts = session.scalars(
                select(SupplierPart).order_by(
                    SupplierPart.supplier_id,
                    SupplierPart.item_id,
                    SupplierPart.valid_from,
                )
            ).all()
            configurations = session.scalars(
                select(ProductConfiguration).order_by(ProductConfiguration.config_id)
            ).all()
            return PLMSnapshot(
                item_revisions=[
                    ItemRevisionOut.model_validate(row) for row in item_revisions
                ],
                document_revisions=[
                    DocumentRevisionOut.model_validate(row)
                    for row in document_revisions
                ],
                bom_lines=[
                    SnapshotBOMLine.model_validate(row) for row in bom_lines
                ],
                relationships=[
                    SnapshotRelationship.model_validate(row) for row in relationships
                ],
                suppliers=[
                    SnapshotSupplier.model_validate(row) for row in suppliers
                ],
                supplier_parts=[
                    SnapshotSupplierPart.model_validate(row) for row in supplier_parts
                ],
                configurations=[
                    SnapshotConfiguration.model_validate(row)
                    for row in configurations
                ],
            )

    def get_bom(
        self,
        item_revision_id: str,
        levels: int | None = 1,
        as_of: date | None = None,
    ) -> list[BOMLineOut]:
        if levels is not None and levels < 1:
            raise ValueError("levels must be at least 1 or None for a full explosion")
        effective_date = self._as_of(as_of)
        with self._session_factory() as session:
            root = session.get(ItemRevision, item_revision_id)
            if root is None:
                raise PLMRecordNotFound(
                    f"Item revision {item_revision_id!r} was not found"
                )
            raw_results: list[BOMLine] = []
            missing_revision_ids: set[str] = set()

            def visit(
                parent_id: str,
                path: list[str],
                visited: set[str],
                depth: int,
            ) -> None:
                lines = self._effective_bom_lines(session, parent_id, effective_date)
                if levels is None and depth > MAX_BOM_DEPTH and lines:
                    raise BOMDepthLimitError(
                        f"BOM traversal exceeds the maximum depth of {MAX_BOM_DEPTH}"
                    )
                for line in lines:
                    raw_results.append(line)
                    child_id = line.child_item_revision_id
                    if child_id in visited:
                        cycle_start = path.index(child_id)
                        raise BOMCycleError(path[cycle_start:] + [child_id])
                    if session.get(ItemRevision, child_id) is None:
                        missing_revision_ids.add(child_id)
                        continue
                    if levels is not None and depth >= levels:
                        continue
                    visited.add(child_id)
                    try:
                        visit(child_id, [*path, child_id], visited, depth + 1)
                    finally:
                        visited.remove(child_id)

            visit(item_revision_id, [item_revision_id], {item_revision_id}, 1)
            if missing_revision_ids:
                raise BOMReferenceError(sorted(missing_revision_ids))
            return [BOMLineOut.model_validate(line) for line in raw_results]

    def get_where_used(
        self, item_id: str, as_of: date | None = None
    ) -> list[WhereUsedOut]:
        effective_date = self._as_of(as_of)
        with self._session_factory() as session:
            item = session.get(Item, item_id)
            if item is None:
                raise PLMRecordNotFound(f"Item {item_id!r} was not found")
            revisions = session.scalars(
                select(ItemRevision)
                .where(ItemRevision.item_id == item_id)
                .order_by(ItemRevision.revision_code)
            ).all()
            result: list[WhereUsedOut] = []
            for revision in revisions:
                if (
                    revision.lifecycle_state != LifecycleState.RELEASED
                    or not _effective(
                        revision.effectivity_start,
                        revision.effectivity_end,
                        effective_date,
                    )
                ):
                    continue
                lines = session.scalars(
                    select(BOMLine)
                    .join(
                        ItemRevision,
                        ItemRevision.item_revision_id
                        == BOMLine.parent_item_revision_id,
                    )
                    .where(BOMLine.child_item_revision_id == revision.item_revision_id)
                    .order_by(BOMLine.parent_item_revision_id, BOMLine.bom_line_id)
                ).all()
                paths: list[list[BOMLineOut]] = []
                parents: dict[str, ItemRevisionOut] = {}
                for line in lines:
                    if not _effective(
                        line.effectivity_start, line.effectivity_end, effective_date
                    ):
                        continue
                    parent = session.get(ItemRevision, line.parent_item_revision_id)
                    if (
                        parent is None
                        or parent.lifecycle_state != LifecycleState.RELEASED
                        or not _effective(
                            parent.effectivity_start,
                            parent.effectivity_end,
                            effective_date,
                        )
                    ):
                        continue
                    parents[parent.item_revision_id] = ItemRevisionOut.model_validate(
                        parent
                    )
                    paths.append([BOMLineOut.model_validate(line)])
                if paths:
                    result.append(
                        WhereUsedOut(
                            item_revision_id=revision.item_revision_id,
                            parents=list(parents.values()),
                            bom_paths=paths,
                        )
                    )
            return result

    def get_related_documents(
        self,
        item_revision_id: str,
        relationship_types: list[str] | None = None,
    ) -> list[RelatedRecordOut]:
        with self._session_factory() as session:
            if session.get(ItemRevision, item_revision_id) is None:
                raise PLMRecordNotFound(
                    f"Item revision {item_revision_id!r} was not found"
                )
            statement = (
                select(Relationship, DocumentRevision, Document)
                .join(
                    DocumentRevision,
                    DocumentRevision.document_revision_id
                    == Relationship.target_document_revision_id,
                )
                .join(Document, Document.document_id == DocumentRevision.document_id)
                .where(Relationship.source_item_revision_id == item_revision_id)
                .order_by(Relationship.relationship_id)
            )
            if relationship_types:
                statement = statement.where(
                    Relationship.relationship_type.in_(relationship_types)
                )
            rows = session.execute(statement).all()
            return [
                RelatedRecordOut(
                    record_type="DocumentRevision",
                    record_id=document_revision.document_revision_id,
                    relationship_id=relationship.relationship_id,
                    relationship_type=relationship.relationship_type.value,
                    provenance=relationship.provenance.value,
                    name=document.title,
                    title=document.title,
                )
                for relationship, document_revision, document in rows
            ]

    def get_lifecycle_state(self, item_revision_id: str) -> str:
        with self._session_factory() as session:
            revision = session.get(ItemRevision, item_revision_id)
            if revision is None:
                raise PLMRecordNotFound(
                    f"Item revision {item_revision_id!r} was not found"
                )
            return _state_value(revision.lifecycle_state)

    def create_change_record(self, payload: dict[str, Any]) -> str:
        raise NotImplementedError("Change-record writes are scheduled for Week 3")

    @staticmethod
    def _effective_bom_lines(
        session: Session, parent_revision_id: str, as_of: date
    ) -> list[BOMLine]:
        lines = session.scalars(
            select(BOMLine)
            .where(BOMLine.parent_item_revision_id == parent_revision_id)
            .order_by(BOMLine.bom_line_id)
        ).all()
        return [
            line
            for line in lines
            if _effective(line.effectivity_start, line.effectivity_end, as_of)
        ]
