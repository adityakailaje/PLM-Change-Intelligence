"""Date-aware BOM and where-used traversal over a PLM dependency graph."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import networkx as nx

UPWARD_EDGE_TYPES = {"contains", "has_top_item"}
DEFAULT_MAX_DEPTH = 20
DEFAULT_MAX_PATHS = 500


@dataclass(frozen=True)
class Step:
    node: str
    edge_key: str
    etype: str
    quantity: Decimal | None


@dataclass(frozen=True)
class CycleHit:
    path: tuple[str, ...]
    edge_key: str


@dataclass(frozen=True)
class ExplosionRow:
    level: int
    path: tuple[str, ...]
    node: str
    quantity_per_parent: Decimal
    extended_quantity: Decimal


@dataclass(frozen=True)
class ExplosionResult:
    rows: tuple[ExplosionRow, ...]
    cycles: tuple[CycleHit, ...]
    truncated: bool


@dataclass(frozen=True)
class BOMCycle:
    members: tuple[str, ...]
    example: tuple[str, ...]


def is_effective(start: date | None, end: date | None, as_of: date) -> bool:
    """Inclusive start, exclusive end; a missing bound is unbounded."""
    return (start is None or start <= as_of) and (end is None or as_of < end)


def intervals_overlap(
    a_start: date | None,
    a_end: date | None,
    b_start: date | None,
    b_end: date | None,
) -> bool:
    """True when two half-open date intervals share a calendar day."""
    a0 = a_start or date.min
    a1 = a_end or date.max
    b0 = b_start or date.min
    b1 = b_end or date.max
    return a0 < b1 and b0 < a1


def revision_is_active(
    graph: nx.MultiDiGraph,
    node: str,
    as_of: date,
    include_superseded: bool = False,
) -> bool:
    attributes = graph.nodes[node]
    if attributes.get("kind") != "item_revision" or not attributes.get("exists", False):
        return False
    allowed_states = {"Released"}
    if include_superseded:
        allowed_states.update({"Superseded", "Obsolete"})
    return attributes.get("lifecycle") in allowed_states and is_effective(
        *attributes.get("eff", (None, None)), as_of
    )


def _active_children(
    graph: nx.MultiDiGraph,
    parent: str,
    as_of: date,
) -> list[tuple[str, str, dict[str, object]]]:
    if not revision_is_active(graph, parent, as_of):
        return []
    active_edges = [
        (child, key, attributes)
        for _, child, key, attributes in graph.out_edges(
            parent, keys=True, data=True
        )
        if attributes.get("etype") == "contains"
        and is_effective(*attributes.get("eff", (None, None)), as_of)
    ]
    return sorted(active_edges, key=lambda edge: (edge[0], edge[1]))


def explode(
    graph: nx.MultiDiGraph,
    root: str,
    *,
    as_of: date,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_paths: int = DEFAULT_MAX_PATHS,
) -> ExplosionResult:
    """Return depth-first BOM rows, extended quantities, cycle hits, and cap status."""
    if root not in graph:
        raise KeyError(f"graph root {root!r} does not exist")
    if max_depth < 1:
        raise ValueError("max_depth must be at least 1")
    if max_paths < 1:
        raise ValueError("max_paths must be at least 1")

    rows: list[ExplosionRow] = []
    cycles: list[CycleHit] = []
    truncated = False

    def visit(
        parent: str,
        path: tuple[str, ...],
        seen: frozenset[str],
        extended_quantity: Decimal,
    ) -> None:
        nonlocal truncated
        children = _active_children(graph, parent, as_of)
        if len(path) - 1 >= max_depth:
            if children:
                truncated = True
            return
        for child, edge_key, attributes in children:
            if len(rows) >= max_paths:
                truncated = True
                return
            quantity = Decimal(str(attributes["quantity"]))
            child_path = (*path, child)
            child_extended_quantity = extended_quantity * quantity
            rows.append(
                ExplosionRow(
                    level=len(child_path) - 1,
                    path=child_path,
                    node=child,
                    quantity_per_parent=quantity,
                    extended_quantity=child_extended_quantity,
                )
            )
            if child in seen:
                cycle_start = path.index(child)
                cycles.append(
                    CycleHit(path=(*path[cycle_start:], child), edge_key=edge_key)
                )
                continue
            if child not in graph or graph.nodes[child].get("kind") != "item_revision":
                continue
            visit(
                child,
                child_path,
                seen | {child},
                child_extended_quantity,
            )

    if revision_is_active(graph, root, as_of):
        visit(root, (root,), frozenset({root}), Decimal(1))
    return ExplosionResult(tuple(rows), tuple(cycles), truncated)


def rollup_quantities(rows: tuple[ExplosionRow, ...] | list[ExplosionRow]) -> dict[str, Decimal]:
    """Sum extended quantities by distinct revision in deterministic ID order."""
    totals: defaultdict[str, Decimal] = defaultdict(Decimal)
    for row in rows:
        totals[row.node] += row.extended_quantity
    return {node: totals[node] for node in sorted(totals)}


def where_used(
    graph: nx.MultiDiGraph,
    start: str,
    *,
    as_of: date,
    include_superseded: bool = False,
    max_depth: int = DEFAULT_MAX_DEPTH,
    max_paths: int = DEFAULT_MAX_PATHS,
) -> tuple[list[tuple[Step, ...]], list[str]]:
    """Return all bounded upward paths and their distinct ancestors."""
    if start not in graph:
        raise KeyError(f"graph start {start!r} does not exist")
    if max_depth < 1:
        raise ValueError("max_depth must be at least 1")
    if max_paths < 1:
        raise ValueError("max_paths must be at least 1")

    paths: list[tuple[Step, ...]] = []

    def parents(node: str) -> list[tuple[str, str, dict[str, object]]]:
        candidates: list[tuple[str, str, dict[str, object]]] = []
        for parent, _, key, attributes in graph.in_edges(
            node, keys=True, data=True
        ):
            edge_type = attributes.get("etype")
            if edge_type not in UPWARD_EDGE_TYPES:
                continue
            if edge_type == "contains":
                if not is_effective(*attributes.get("eff", (None, None)), as_of):
                    continue
                if not revision_is_active(
                    graph, parent, as_of, include_superseded
                ):
                    continue
            else:
                if not is_effective(*attributes.get("eff", (None, None)), as_of):
                    continue
                if (
                    not graph.nodes[parent].get("exists", False)
                    or graph.nodes[parent].get("kind") != "configuration"
                    or not revision_is_active(
                        graph, node, as_of, include_superseded
                    )
                ):
                    continue
            candidates.append((parent, key, attributes))
        return sorted(candidates, key=lambda row: (row[0], row[1]))

    def walk(
        node: str,
        trail: tuple[Step, ...],
        seen: frozenset[str],
    ) -> None:
        if len(paths) >= max_paths:
            return
        available = [row for row in parents(node) if row[0] not in seen]
        if not available or len(trail) >= max_depth:
            if trail:
                paths.append(trail)
            return
        for parent, edge_key, attributes in available:
            step = Step(
                node=parent,
                edge_key=edge_key,
                etype=str(attributes["etype"]),
                quantity=(
                    Decimal(str(attributes["quantity"]))
                    if attributes.get("quantity") is not None
                    else None
                ),
            )
            walk(parent, (*trail, step), seen | {parent})
            if len(paths) >= max_paths:
                return

    walk(start, (), frozenset({start}))
    ancestors = sorted({step.node for path in paths for step in path})
    return paths, ancestors


def format_path(start: str, path: tuple[Step, ...] | list[Step]) -> str:
    """Format an upward path as record IDs connected by typed edges."""
    parts = [start]
    for step in path:
        parts.append(f"<-[{step.etype}:{step.edge_key}]- {step.node}")
    return " ".join(parts)


def _example_cycle(graph: nx.DiGraph, members: set[str]) -> tuple[str, ...]:
    allowed = members

    def find(
        start: str, node: str, path: list[str], active: set[str]
    ) -> tuple[str, ...] | None:
        for neighbor in sorted(set(graph.successors(node)) & allowed):
            if neighbor == start:
                return (*path, start)
            if neighbor in active:
                continue
            active.add(neighbor)
            path.append(neighbor)
            result = find(start, neighbor, path, active)
            if result is not None:
                return result
            path.pop()
            active.remove(neighbor)
        return None

    for start in sorted(members):
        path = [start]
        active = {start}
        example = find(start, start, path, active)
        if example is not None:
            return example
    raise ValueError("strongly connected component has no cycle")


def bom_cycles(graph: nx.MultiDiGraph) -> list[BOMCycle]:
    """Return sorted strongly connected BOM components and an example per cycle."""
    bom_graph = nx.DiGraph()
    bom_graph.add_nodes_from(sorted(graph.nodes))
    bom_edges = sorted(
        (source, target)
        for source, target, attributes in graph.edges(data=True)
        if attributes.get("etype") == "contains"
    )
    bom_graph.add_edges_from(bom_edges)
    cycles: list[BOMCycle] = []
    for component in nx.strongly_connected_components(bom_graph):
        members = set(component)
        self_loop = len(members) == 1 and bom_graph.has_edge(
            next(iter(members)), next(iter(members))
        )
        if len(members) > 1 or self_loop:
            cycles.append(
                BOMCycle(
                    members=tuple(sorted(members)),
                    example=_example_cycle(bom_graph, members),
                )
            )
    return sorted(cycles, key=lambda cycle: cycle.members)
