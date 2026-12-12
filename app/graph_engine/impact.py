"""Deterministic, policy-driven impact analysis over a PLM snapshot graph."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import date

import networkx as nx

from app.graph_engine.policy import (
    AbsenceRule,
    ChangeTypePolicy,
    ConditionalRule,
    ImpactPolicy,
)
from app.graph_engine.traversal import Step, where_used
from app.schemas.impact import (
    ChangeInput,
    ImpactFinding,
    ImpactReport,
    PathStep,
)
from app.schemas.snapshot import PLMSnapshot

_PRECEDENCE = {"conditional": 0, "derived": 1, "direct": 2}


class UnknownRecord(LookupError):
    """Raised when an exact target record ID is absent from the snapshot."""


@dataclass
class _FindingDraft:
    target_id: str
    link_basis: str
    revision_need: str
    evidence_status: str
    reviewer_function: str
    rationale: str
    policy_rule: str | None
    rank: int
    paths: set[tuple[PathStep, ...]] = field(default_factory=set)
    evidence_refs: set[str] = field(default_factory=set)


def _known_ids(snapshot: PLMSnapshot) -> set[str]:
    known = {
        row.item_revision_id
        for row in snapshot.item_revisions
    } | {row.item_id for row in snapshot.item_revisions}
    known.update(
        row.document_revision_id for row in snapshot.document_revisions
    )
    known.update(row.document_id for row in snapshot.document_revisions)
    known.update(row.supplier_id for row in snapshot.suppliers)
    known.update(row.config_id for row in snapshot.configurations)
    return known


def resolve_ids(
    ids: list[str] | tuple[str, ...], snapshot: PLMSnapshot
) -> tuple[list[str], list[str]]:
    """Resolve exact IDs against a snapshot; never guess or fuzzy-match."""
    known = _known_ids(snapshot)
    unique_ids = sorted(set(ids))
    resolved = [record_id for record_id in unique_ids if record_id in known]
    unresolved = [record_id for record_id in unique_ids if record_id not in known]
    return resolved, unresolved


def _root_path(root: str) -> tuple[PathStep, ...]:
    return (PathStep(node=root, etype="root", edge_key=""),)


def _step_path(root: str, steps: tuple[Step, ...]) -> tuple[PathStep, ...]:
    return (
        *_root_path(root),
        *(
            PathStep(node=step.node, etype=step.etype, edge_key=step.edge_key)
            for step in steps
        ),
    )


def _target_kind(graph: nx.MultiDiGraph, target_id: str) -> str:
    kind = graph.nodes[target_id].get("kind")
    if kind not in {
        "item",
        "item_revision",
        "document",
        "document_revision",
        "supplier",
        "configuration",
    }:
        raise ValueError(f"unsupported target kind {kind!r} for {target_id!r}")
    return str(kind)


def _format_rationale(template: str, record_id: str, change: ChangeInput) -> str:
    return template.format(
        record_id=record_id,
        target_id=change.target_item_revision_id,
        change_type=change.change_type,
    )


def _add_draft(
    drafts: dict[str, _FindingDraft],
    *,
    target_id: str,
    link_basis: str,
    revision_need: str,
    evidence_status: str,
    reviewer_function: str,
    rationale: str,
    paths: list[tuple[PathStep, ...]],
    evidence_refs: set[str] | list[str],
    policy_rule: str | None = None,
) -> None:
    rank = _PRECEDENCE[link_basis]
    current = drafts.get(target_id)
    if current is None:
        current = _FindingDraft(
            target_id=target_id,
            link_basis=link_basis,
            revision_need=revision_need,
            evidence_status=evidence_status,
            reviewer_function=reviewer_function,
            rationale=rationale,
            policy_rule=policy_rule,
            rank=rank,
        )
        drafts[target_id] = current
    elif rank > current.rank:
        current.link_basis = link_basis
        current.revision_need = revision_need
        current.evidence_status = evidence_status
        current.reviewer_function = reviewer_function
        current.rationale = rationale
        current.policy_rule = policy_rule
        current.rank = rank
    elif rank == current.rank:
        current.rationale = min(current.rationale, rationale)
        current.reviewer_function = min(current.reviewer_function, reviewer_function)
        current.revision_need = min(current.revision_need, revision_need)
        if policy_rule is not None:
            current.policy_rule = min(current.policy_rule or policy_rule, policy_rule)
    current.paths.update(paths)
    current.evidence_refs.update(evidence_refs)


def _linked_direct_documents(
    graph: nx.MultiDiGraph,
    target_id: str,
    policy: ChangeTypePolicy,
) -> list[tuple[str, str, str]]:
    linked: list[tuple[str, str, str]] = []
    for _, record_id, key, attributes in graph.out_edges(
        target_id, keys=True, data=True
    ):
        edge_type = attributes.get("etype")
        if (
            edge_type in policy.direct
            and graph.nodes[record_id].get("kind") == "document_revision"
            and graph.nodes[record_id].get("exists", False)
        ):
            linked.append((record_id, str(edge_type), str(key)))
    return sorted(linked)


def _apply_document_chain(
    graph: nx.MultiDiGraph,
    change: ChangeInput,
    policy: ChangeTypePolicy,
    drafts: dict[str, _FindingDraft],
) -> None:
    chain_policy = policy.derived.document_chain
    if not chain_policy.enabled:
        return
    queue: deque[
        tuple[str, tuple[PathStep, ...], frozenset[str], int, tuple[str, ...]]
    ] = deque()
    root = change.target_item_revision_id
    for document_id, edge_type, edge_key in _linked_direct_documents(
        graph, root, policy
    ):
        initial_path = (
            *_root_path(root),
            PathStep(node=document_id, etype=edge_type, edge_key=edge_key),
        )
        queue.append((document_id, initial_path, frozenset({root, document_id}), 0, (edge_key,)))

    while queue:
        node, path, seen, hops, evidence = queue.popleft()
        if hops >= chain_policy.max_hops:
            continue
        edges = sorted(
            (
                target,
                str(key),
                attributes,
            )
            for _, target, key, attributes in graph.out_edges(
                node, keys=True, data=True
            )
            if attributes.get("etype") in chain_policy.relationship_types
        )
        for target, edge_key, attributes in edges:
            if target in seen:
                continue
            child_path = (
                *path,
                PathStep(
                    node=target,
                    etype=str(attributes["etype"]),
                    edge_key=edge_key,
                ),
            )
            child_evidence = (*evidence, edge_key)
            _add_draft(
                drafts,
                target_id=target,
                link_basis="derived",
                revision_need=chain_policy.revision_need,
                evidence_status="verified_structured_link",
                reviewer_function=chain_policy.reviewer,
                rationale=_format_rationale(
                    chain_policy.rationale, target, change
                ),
                paths=[child_path],
                evidence_refs=set(child_evidence),
            )
            if graph.nodes[target].get("kind") == "document_revision":
                queue.append(
                    (
                        target,
                        child_path,
                        seen | {target},
                        hops + 1,
                        child_evidence,
                    )
                )


def _apply_conditional_rules(
    snapshot: PLMSnapshot,
    change: ChangeInput,
    rules: list[ConditionalRule],
    where_used_paths: list[tuple[Step, ...]],
    drafts: dict[str, _FindingDraft],
) -> None:
    root = change.target_item_revision_id
    candidate_paths = [
        _step_path(root, path)
        for path in where_used_paths
        if path
    ]
    for rule in rules:
        documents = sorted(
            (
                row
                for row in snapshot.document_revisions
                if row.document_id.startswith(f"{rule.document_family}-")
            ),
            key=lambda row: row.document_revision_id,
        )
        for document in documents:
            target_id = document.document_revision_id
            paths = [
                (
                    *path,
                    PathStep(
                        node=target_id,
                        etype="rule",
                        edge_key=rule.id,
                    ),
                )
                for path in candidate_paths
            ]
            if not paths:
                continue
            _add_draft(
                drafts,
                target_id=target_id,
                link_basis="conditional",
                revision_need=rule.revision_need,
                evidence_status="rule_generated",
                reviewer_function=rule.reviewer,
                rationale=_format_rationale(rule.rationale, target_id, change),
                paths=paths,
                evidence_refs=[],
                policy_rule=rule.id,
            )


def _apply_absence_rules(
    snapshot: PLMSnapshot,
    graph: nx.MultiDiGraph,
    change: ChangeInput,
    rules: list[AbsenceRule],
    drafts: dict[str, _FindingDraft],
) -> None:
    root = change.target_item_revision_id
    direct_document_ids = {
        target
        for _, target, _, attributes in graph.out_edges(root, keys=True, data=True)
        if graph.nodes[target].get("kind") == "document_revision"
        and attributes.get("etype") != "contains"
    }
    for rule in rules:
        family_found = any(
            row.document_id.upper().startswith(f"{rule.document_family.upper()}-")
            for row in snapshot.document_revisions
            if row.document_revision_id in direct_document_ids
        )
        if family_found:
            continue
        target_id = change.target_item_revision_id
        _add_draft(
            drafts,
            target_id=target_id,
            link_basis="conditional",
            revision_need=rule.revision_need,
            evidence_status="rule_generated",
            reviewer_function=rule.reviewer,
            rationale=_format_rationale(rule.rationale, target_id, change),
            paths=[
                (
                    *_root_path(root),
                    PathStep(node=target_id, etype="rule", edge_key=rule.id),
                )
            ],
            evidence_refs=[],
            policy_rule=rule.id,
        )


def _collect_drafts(
    snapshot: PLMSnapshot,
    graph: nx.MultiDiGraph,
    policy: ImpactPolicy,
    change: ChangeInput,
    as_of: date,
) -> dict[str, _FindingDraft]:
    type_policy = policy.for_change_type(change.change_type)
    target_id = change.target_item_revision_id
    drafts: dict[str, _FindingDraft] = {}

    if target_id not in graph or not graph.nodes[target_id].get("exists", False):
        raise UnknownRecord(f"unknown target item revision {target_id!r}")

    for _, record_id, key, attributes in sorted(
        graph.out_edges(target_id, keys=True, data=True),
        key=lambda edge: (edge[1], str(edge[2])),
    ):
        edge_type = attributes.get("etype")
        direct_rule = type_policy.direct.get(edge_type)
        if direct_rule is None:
            continue
        _add_draft(
            drafts,
            target_id=record_id,
            link_basis="direct",
            revision_need=direct_rule.revision_need,
            evidence_status="verified_structured_link",
            reviewer_function=direct_rule.reviewer,
            rationale=_format_rationale(direct_rule.rationale, record_id, change),
            paths=[
                (
                    *_root_path(target_id),
                    PathStep(node=record_id, etype=str(edge_type), edge_key=str(key)),
                )
            ],
            evidence_refs={str(key)},
        )

    target_item_id = graph.nodes[target_id].get("item_id")
    supplier_rule = type_policy.supplier_part
    if target_item_id is not None and supplier_rule is not None:
        supplier_rows = sorted(
            (
                row
                for row in snapshot.supplier_parts
                if row.item_id == target_item_id
                and row.valid_from <= as_of
                and (row.valid_to is None or as_of < row.valid_to)
            ),
            key=lambda row: (row.supplier_id, row.valid_from),
        )
        for row in supplier_rows:
            row_key = (
                f"SUPPLIER_PART:{row.supplier_id}:{row.item_id}:"
                f"{row.valid_from.isoformat()}"
            )
            _add_draft(
                drafts,
                target_id=row.supplier_id,
                link_basis="direct",
                revision_need=supplier_rule.revision_need,
                evidence_status="verified_structured_link",
                reviewer_function=supplier_rule.reviewer,
                rationale=_format_rationale(
                    supplier_rule.rationale, row.supplier_id, change
                ),
                paths=[
                    (
                        *_root_path(target_id),
                        PathStep(
                            node=row.supplier_id,
                            etype="supplier_part",
                            edge_key=row_key,
                        ),
                    )
                ],
                evidence_refs={row_key},
            )

    where_used_rule = type_policy.derived.where_used
    paths: list[tuple[Step, ...]] = []
    if where_used_rule.enabled is not False:
        paths, _ = where_used(graph, target_id, as_of=as_of)
        root_path = _root_path(target_id)
        for path in paths:
            current_path = list(root_path)
            evidence_refs: set[str] = set()
            for step in path:
                current_path.append(
                    PathStep(node=step.node, etype=step.etype, edge_key=step.edge_key)
                )
                if step.edge_key:
                    evidence_refs.add(step.edge_key)
                node_kind = graph.nodes[step.node].get("kind")
                reviewer = (
                    where_used_rule.configuration_reviewer
                    if node_kind == "configuration"
                    and where_used_rule.configuration_reviewer is not None
                    else where_used_rule.reviewer
                )
                _add_draft(
                    drafts,
                    target_id=step.node,
                    link_basis="derived",
                    revision_need=where_used_rule.revision_need,
                    evidence_status="verified_structured_link",
                    reviewer_function=reviewer,
                    rationale=_format_rationale(
                        where_used_rule.rationale, step.node, change
                    ),
                    paths=[tuple(current_path)],
                    evidence_refs=set(evidence_refs),
                )

    _apply_document_chain(graph, change, type_policy, drafts)
    _apply_conditional_rules(
        snapshot, change, type_policy.conditional_rules, paths, drafts
    )
    _apply_absence_rules(
        snapshot, graph, change, type_policy.absence_rules, drafts
    )
    return drafts


def analyse_change(
    snapshot: PLMSnapshot,
    graph: nx.MultiDiGraph,
    policy: ImpactPolicy,
    change_input: ChangeInput,
    as_of: date,
) -> ImpactReport:
    """Produce stable, evidence-backed findings from explicit inputs only."""
    resolved_target, unresolved_target = resolve_ids(
        [change_input.target_item_revision_id], snapshot
    )
    if unresolved_target or not resolved_target:
        raise UnknownRecord(
            f"unknown target item revision "
            f"{change_input.target_item_revision_id!r}"
        )

    drafts = _collect_drafts(snapshot, graph, policy, change_input, as_of)
    candidate_ids = sorted(drafts)
    resolved_ids, unresolved_ids = resolve_ids(
        [*candidate_ids, *change_input.proposed_record_references], snapshot
    )
    resolved_set = set(resolved_ids)
    unresolved = set(unresolved_ids)
    findings: list[ImpactFinding] = []
    for index, target_id in enumerate(
        (record_id for record_id in candidate_ids if record_id in resolved_set),
        start=1,
    ):
        draft = drafts[target_id]
        findings.append(
            ImpactFinding(
                finding_id=f"{change_input.ecr_id}-F{index:03d}",
                ecr_id=change_input.ecr_id,
                target_id=target_id,
                target_kind=_target_kind(graph, target_id),
                link_basis=draft.link_basis,
                revision_need=draft.revision_need,
                evidence_status=draft.evidence_status,
                reviewer_function=draft.reviewer_function,
                paths=[
                    list(path)
                    for path in sorted(
                        draft.paths,
                        key=lambda candidate: tuple(
                            (step.node, step.etype, step.edge_key)
                            for step in candidate
                        ),
                    )
                ],
                rationale=draft.rationale,
                evidence_refs=sorted(draft.evidence_refs),
                policy_rule=draft.policy_rule,
            )
        )

    return ImpactReport(
        findings=findings,
        snapshot_hash=snapshot.snapshot_hash,
        as_of=as_of,
        policy_hash=policy.policy_hash,
        unresolved_ids=sorted(unresolved),
    )
