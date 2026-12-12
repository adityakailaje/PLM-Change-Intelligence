"""Vendor-neutral PLM adapter contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Any

from app.schemas.plm import (
    BOMLineOut,
    ItemOut,
    ItemRevisionOut,
    RelatedRecordOut,
    WhereUsedOut,
)
from app.schemas.snapshot import PLMSnapshot


class PLMAdapter(ABC):
    """Expose PLM operations without leaking persistence-layer types."""

    @abstractmethod
    def get_item(self, item_id: str) -> ItemOut:
        """Return one item by its stable identifier."""

    @abstractmethod
    def get_revision(
        self,
        item_id: str,
        revision_code: str | None = None,
        as_of: date | None = None,
    ) -> ItemRevisionOut:
        """Return an exact revision or the revision effective on a date."""

    @abstractmethod
    def list_revisions(self, item_id: str) -> list[ItemRevisionOut]:
        """Return all revisions belonging to one item."""

    @abstractmethod
    def get_snapshot(self) -> PLMSnapshot:
        """Return a consistent, read-only snapshot of graph source rows."""

    @abstractmethod
    def get_bom(
        self,
        item_revision_id: str,
        levels: int | None = 1,
        as_of: date | None = None,
    ) -> list[BOMLineOut]:
        """Return one BOM level or a complete, cycle-checked explosion."""

    @abstractmethod
    def get_where_used(
        self, item_id: str, as_of: date | None = None
    ) -> list[WhereUsedOut]:
        """Return direct parent uses for item revisions effective on a date."""

    @abstractmethod
    def get_related_documents(
        self,
        item_revision_id: str,
        relationship_types: list[str] | None = None,
    ) -> list[RelatedRecordOut]:
        """Return linked document revisions, optionally filtered by link type."""

    @abstractmethod
    def get_lifecycle_state(self, item_revision_id: str) -> str:
        """Return the lifecycle state for an item revision."""

    @abstractmethod
    def create_change_record(self, payload: dict[str, Any]) -> str:
        """Create a change record when write operations are implemented."""
