"""Print clean-seed revision dates and flag C-05 lifecycle risks."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from app.graph_engine.traversal import intervals_overlap, is_effective
from scripts.impact_runtime import clean_seed_graph

AS_OF = date(2026, 6, 1)
UNRELEASED = frozenset({"InWork", "InReview"})


def main() -> None:
    with clean_seed_graph() as (snapshot, graph):
        revisions_by_item: dict[str, list] = defaultdict(list)
        for revision in snapshot.item_revisions:
            revisions_by_item[revision.item_id].append(revision)

        print(f"as_of={AS_OF.isoformat()}")
        print("=== item revisions ===")
        for item_id in sorted(revisions_by_item):
            print(f"\n{item_id}")
            for revision in sorted(
                revisions_by_item[item_id], key=lambda row: row.item_revision_id
            ):
                print(
                    f"  {revision.item_revision_id}  state={revision.lifecycle_state}"
                    f"  released_at={revision.released_at}"
                    f"  effectivity={revision.effectivity_start}/{revision.effectivity_end}"
                )

        documents_by_id: dict[str, list] = defaultdict(list)
        for revision in snapshot.document_revisions:
            documents_by_id[revision.document_id].append(revision)
        print("\n=== document revisions ===")
        for document_id in sorted(documents_by_id):
            print(f"\n{document_id}")
            for revision in sorted(
                documents_by_id[document_id],
                key=lambda row: row.document_revision_id,
            ):
                print(
                    f"  {revision.document_revision_id}  state={revision.lifecycle_state}"
                    f"  issue_date={revision.issue_date}"
                )

        overlap_flags: list[str] = []
        for item_id, revisions in sorted(revisions_by_item.items()):
            released = [
                row for row in revisions if row.lifecycle_state == "Released"
            ]
            for index, left in enumerate(released):
                for right in released[index + 1 :]:
                    if intervals_overlap(
                        left.effectivity_start,
                        left.effectivity_end,
                        right.effectivity_start,
                        right.effectivity_end,
                    ):
                        overlap_flags.append(
                            f"{left.item_revision_id} overlaps {right.item_revision_id}"
                        )

        stale_plans: list[str] = []
        latest_released = {}
        for item_id, revisions in revisions_by_item.items():
            candidates = [
                row
                for row in revisions
                if row.lifecycle_state == "Released" and row.released_at is not None
            ]
            if not candidates:
                continue
            latest_released[item_id] = max(
                candidates,
                key=lambda row: (row.released_at, row.item_revision_id),
            )
        document_issue = {
            row.document_revision_id: row.issue_date
            for row in snapshot.document_revisions
        }
        item_id_by_revision = {
            row.item_revision_id: row.item_id for row in snapshot.item_revisions
        }
        for relationship in snapshot.relationships:
            if relationship.relationship_type != "inspected_by":
                continue
            source_id = relationship.source_item_revision_id
            target_id = relationship.target_document_revision_id
            if source_id is None or target_id is None:
                continue
            item_id = item_id_by_revision.get(source_id)
            latest = latest_released.get(item_id) if item_id else None
            issue_date = document_issue.get(target_id)
            if latest is None or issue_date is None or latest.released_at is None:
                continue
            if issue_date < latest.released_at.date():
                stale_plans.append(
                    f"{target_id} issued {issue_date} before {latest.item_revision_id}"
                    f" released {latest.released_at.date()}"
                )

        unreleased_children: list[str] = []
        revision_state = {
            row.item_revision_id: row.lifecycle_state
            for row in snapshot.item_revisions
        }
        for line in snapshot.bom_lines:
            parent_id = line.parent_item_revision_id
            child_id = line.child_item_revision_id
            parent = graph.nodes.get(parent_id, {})
            if parent.get("kind") != "item_revision" or parent.get("exists") is not True:
                continue
            if parent.get("lifecycle") != "Released":
                continue
            if not is_effective(*parent.get("eff", (None, None)), AS_OF):
                continue
            if not is_effective(line.effectivity_start, line.effectivity_end, AS_OF):
                continue
            child_state = revision_state.get(child_id)
            if child_state in UNRELEASED:
                unreleased_children.append(
                    f"{parent_id} contains unreleased {child_id} ({child_state})"
                )

        print("\n=== flags ===")
        print(f"released effectivity overlaps: {len(overlap_flags)}")
        for flag in overlap_flags:
            print(f"  {flag}")
        print(f"stale inspection plans: {len(stale_plans)}")
        for flag in stale_plans:
            print(f"  {flag}")
        print(f"released parents with unreleased children: {len(unreleased_children)}")
        for flag in unreleased_children:
            print(f"  {flag}")


if __name__ == "__main__":
    main()
