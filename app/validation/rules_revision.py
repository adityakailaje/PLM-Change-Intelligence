"""Revision, lifecycle, effectivity, and quality validation rules."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from app.graph_engine.traversal import intervals_overlap, is_effective
from app.schemas.plm import DocumentRevisionOut, ItemRevisionOut
from app.validation.engine import RuleContext, Severity, _issue, rule


def _active_parent(ctx: RuleContext, parent_id: str) -> bool:
    if parent_id not in ctx.graph:
        return False
    attributes = ctx.graph.nodes[parent_id]
    if attributes.get("kind") != "item_revision" or attributes.get("exists") is not True:
        return False
    if attributes.get("lifecycle") not in ctx.config.lifecycle_sets.active_parent_states:
        return False
    return is_effective(*attributes.get("eff", (None, None)), ctx.as_of)


def _bom_child_state_issues(
    ctx: RuleContext,
    *,
    rule_id: str,
    severity: Severity,
    disallowed_states: frozenset[str],
    state_label: str,
):
    for line in sorted(ctx.snapshot.bom_lines, key=lambda row: row.bom_line_id):
        if not is_effective(line.effectivity_start, line.effectivity_end, ctx.as_of):
            continue
        if not _active_parent(ctx, line.parent_item_revision_id):
            continue
        child_id = line.child_item_revision_id
        if child_id not in ctx.graph:
            continue
        child = ctx.graph.nodes[child_id]
        if child.get("kind") != "item_revision" or child.get("exists") is not True:
            continue
        child_state = child.get("lifecycle")
        if child_state in disallowed_states:
            yield _issue(
                rule_id,
                severity,
                (
                    line.parent_item_revision_id,
                    line.bom_line_id,
                    child_id,
                ),
                (
                    f"Active BOM line {line.bom_line_id} under "
                    f"{line.parent_item_revision_id} references {state_label} "
                    f"child {child_id} ({child_state})."
                ),
                {
                    "bom_line_id": line.bom_line_id,
                    "parent_item_revision_id": line.parent_item_revision_id,
                    "child_item_revision_id": child_id,
                    "child_lifecycle_state": child_state,
                },
            )


@rule("REV-OBSOLETE-USE", Severity.BLOCK)
def rev_obsolete_use(ctx: RuleContext):
    """Flag active Released parents containing an Obsolete child revision."""
    return _bom_child_state_issues(
        ctx,
        rule_id="REV-OBSOLETE-USE",
        severity=Severity.BLOCK,
        disallowed_states=ctx.config.lifecycle_sets.obsolete_child_states,
        state_label="obsolete",
    )


@rule("REV-UNRELEASED-USE", Severity.BLOCK)
def rev_unreleased_use(ctx: RuleContext):
    """Flag active Released parents containing an unreleased child revision."""
    return _bom_child_state_issues(
        ctx,
        rule_id="REV-UNRELEASED-USE",
        severity=Severity.BLOCK,
        disallowed_states=ctx.config.lifecycle_sets.unreleased_child_states,
        state_label="unreleased",
    )


def _unique_current_released_by_item(ctx: RuleContext) -> dict[str, ItemRevisionOut]:
    by_item: dict[str, list[ItemRevisionOut]] = defaultdict(list)
    active_states = ctx.config.lifecycle_sets.active_parent_states
    for revision in ctx.snapshot.item_revisions:
        if revision.lifecycle_state in active_states and is_effective(
            revision.effectivity_start, revision.effectivity_end, ctx.as_of
        ):
            by_item[revision.item_id].append(revision)
    return {
        item_id: revisions[0]
        for item_id, revisions in by_item.items()
        if len(revisions) == 1
    }


@rule("REV-DOC-MISMATCH", Severity.WARN)
def rev_doc_mismatch(ctx: RuleContext):
    """Flag Released documents linked only to a non-current item revision."""
    item_revs = {
        row.item_revision_id: row for row in ctx.snapshot.item_revisions
    }
    doc_revs: dict[str, DocumentRevisionOut] = {
        row.document_revision_id: row for row in ctx.snapshot.document_revisions
    }
    current_by_item = _unique_current_released_by_item(ctx)
    active_states = ctx.config.lifecycle_sets.active_parent_states

    current_doc_links: set[tuple[str, str, str]] = set()
    for rel in ctx.snapshot.relationships:
        if rel.source_item_revision_id is None or rel.target_document_revision_id is None:
            continue
        target_doc = doc_revs.get(rel.target_document_revision_id)
        if target_doc is None:
            continue
        current_doc_links.add(
            (rel.source_item_revision_id, rel.relationship_type, target_doc.document_id)
        )

    for rel in sorted(ctx.snapshot.relationships, key=lambda row: row.relationship_id):
        if rel.source_item_revision_id is None or rel.target_document_revision_id is None:
            continue
        source_rev = item_revs.get(rel.source_item_revision_id)
        target_doc = doc_revs.get(rel.target_document_revision_id)
        if source_rev is None or target_doc is None:
            continue
        if target_doc.lifecycle_state not in active_states:
            continue
        current_rev = current_by_item.get(source_rev.item_id)
        if current_rev is None or current_rev.item_revision_id == source_rev.item_revision_id:
            continue
        if (
            current_rev.item_revision_id,
            rel.relationship_type,
            target_doc.document_id,
        ) in current_doc_links:
            continue
        yield _issue(
            "REV-DOC-MISMATCH",
            Severity.WARN,
            (
                source_rev.item_revision_id,
                current_rev.item_revision_id,
                target_doc.document_revision_id,
                rel.relationship_id,
            ),
            (
                f"Released document {target_doc.document_revision_id} is linked via "
                f"{rel.relationship_id} to non-current {source_rev.item_revision_id} "
                f"while {current_rev.item_revision_id} has no {rel.relationship_type} "
                f"link to {target_doc.document_id}."
            ),
            {
                "relationship_id": rel.relationship_id,
                "relationship_type": rel.relationship_type,
                "source_item_revision_id": source_rev.item_revision_id,
                "current_item_revision_id": current_rev.item_revision_id,
                "document_revision_id": target_doc.document_revision_id,
            },
        )


@rule("EFF-OVERLAP", Severity.BLOCK)
def eff_overlap(ctx: RuleContext) -> Iterable:
    """Flag pairs of Released revisions of the same item with overlapping effectivity."""
    by_item: dict[str, list[ItemRevisionOut]] = defaultdict(list)
    active_states = ctx.config.lifecycle_sets.active_parent_states
    for revision in ctx.snapshot.item_revisions:
        if revision.lifecycle_state in active_states:
            by_item[revision.item_id].append(revision)

    for item_id in sorted(by_item):
        released = sorted(by_item[item_id], key=lambda row: row.item_revision_id)
        for index, left in enumerate(released):
            for right in released[index + 1 :]:
                if intervals_overlap(
                    left.effectivity_start,
                    left.effectivity_end,
                    right.effectivity_start,
                    right.effectivity_end,
                ):
                    yield _issue(
                        "EFF-OVERLAP",
                        Severity.BLOCK,
                        (left.item_revision_id, right.item_revision_id),
                        (
                            f"Released revisions {left.item_revision_id} and "
                            f"{right.item_revision_id} of {item_id} have overlapping "
                            "effectivity intervals."
                        ),
                        {
                            "item_id": item_id,
                            "left_revision_id": left.item_revision_id,
                            "right_revision_id": right.item_revision_id,
                        },
                    )


@rule("QUAL-STALE-PLAN", Severity.WARN)
def qual_stale_plan(ctx: RuleContext):
    """Flag inspected_by links whose inspection plan predates latest item release."""
    active_states = ctx.config.lifecycle_sets.active_parent_states
    item_revs = {
        row.item_revision_id: row for row in ctx.snapshot.item_revisions
    }
    doc_revs = {
        row.document_revision_id: row for row in ctx.snapshot.document_revisions
    }

    by_item: dict[str, list[ItemRevisionOut]] = defaultdict(list)
    for revision in ctx.snapshot.item_revisions:
        if revision.lifecycle_state in active_states and revision.released_at is not None:
            by_item[revision.item_id].append(revision)

    latest_released = {
        item_id: max(
            revisions,
            key=lambda row: (row.released_at, row.item_revision_id),
        )
        for item_id, revisions in by_item.items()
    }

    for rel in sorted(ctx.snapshot.relationships, key=lambda row: row.relationship_id):
        if rel.relationship_type != "inspected_by":
            continue
        if rel.source_item_revision_id is None or rel.target_document_revision_id is None:
            continue
        source_rev = item_revs.get(rel.source_item_revision_id)
        target_doc = doc_revs.get(rel.target_document_revision_id)
        if source_rev is None or target_doc is None:
            continue
        if source_rev.lifecycle_state not in active_states:
            continue
        latest = latest_released.get(source_rev.item_id)
        if latest is None or latest.released_at is None or target_doc.issue_date is None:
            continue
        if target_doc.issue_date < latest.released_at.date():
            yield _issue(
                "QUAL-STALE-PLAN",
                Severity.WARN,
                (
                    source_rev.item_revision_id,
                    target_doc.document_revision_id,
                    rel.relationship_id,
                ),
                (
                    f"Inspection plan {target_doc.document_revision_id} issued on "
                    f"{target_doc.issue_date.isoformat()} predates release of "
                    f"{latest.item_revision_id} on {latest.released_at.date().isoformat()}."
                ),
                {
                    "relationship_id": rel.relationship_id,
                    "source_item_revision_id": source_rev.item_revision_id,
                    "latest_released_revision_id": latest.item_revision_id,
                    "document_revision_id": target_doc.document_revision_id,
                    "issue_date": target_doc.issue_date.isoformat(),
                    "released_date": latest.released_at.date().isoformat(),
                },
            )
