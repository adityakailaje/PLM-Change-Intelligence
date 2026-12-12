"""Build deterministic in-memory dependency graphs from PLM snapshots."""

from __future__ import annotations

from collections import deque
from html import escape

import networkx as nx

from app.schemas.snapshot import PLMSnapshot


def _add_edge(
    graph: nx.MultiDiGraph,
    source: str,
    target: str,
    key: str,
    edge_type: str,
    provenance: str,
    **attributes: object,
) -> None:
    for node in (source, target):
        if node not in graph:
            graph.add_node(node, kind="unknown", exists=False)
    graph.add_edge(
        source,
        target,
        key=key,
        etype=edge_type,
        provenance=provenance,
        **attributes,
    )


def build_graph(snapshot: PLMSnapshot) -> tuple[nx.MultiDiGraph, dict[str, list[str]]]:
    """Build the directed PLM graph and an item-ID-to-revisions index."""
    graph = nx.MultiDiGraph()
    item_index: dict[str, list[str]] = {}

    for revision in sorted(
        snapshot.item_revisions, key=lambda row: row.item_revision_id
    ):
        graph.add_node(
            revision.item_revision_id,
            kind="item_revision",
            item_id=revision.item_id,
            lifecycle=revision.lifecycle_state,
            eff=(revision.effectivity_start, revision.effectivity_end),
            exists=True,
        )
        item_index.setdefault(revision.item_id, []).append(revision.item_revision_id)

    for revision in sorted(
        snapshot.document_revisions, key=lambda row: row.document_revision_id
    ):
        graph.add_node(
            revision.document_revision_id,
            kind="document_revision",
            document_id=revision.document_id,
            lifecycle=revision.lifecycle_state,
            exists=True,
        )

    for supplier in sorted(snapshot.suppliers, key=lambda row: row.supplier_id):
        graph.add_node(
            supplier.supplier_id,
            kind="supplier",
            name=supplier.name,
            exists=True,
        )

    for configuration in sorted(
        snapshot.configurations, key=lambda row: row.config_id
    ):
        graph.add_node(
            configuration.config_id,
            kind="configuration",
            name=configuration.name,
            eff=(configuration.effectivity_start, configuration.effectivity_end),
            exists=True,
        )

    for configuration in sorted(
        snapshot.configurations, key=lambda row: row.config_id
    ):
        _add_edge(
            graph,
            configuration.config_id,
            configuration.top_item_revision_id,
            f"TOP:{configuration.config_id}",
            "has_top_item",
            "stored",
            eff=(configuration.effectivity_start, configuration.effectivity_end),
        )

    for line in sorted(snapshot.bom_lines, key=lambda row: row.bom_line_id):
        _add_edge(
            graph,
            line.parent_item_revision_id,
            line.child_item_revision_id,
            line.bom_line_id,
            "contains",
            "stored",
            quantity=line.quantity,
            find_number=line.find_number,
            eff=(line.effectivity_start, line.effectivity_end),
        )

    for relationship in sorted(
        snapshot.relationships, key=lambda row: row.relationship_id
    ):
        _add_edge(
            graph,
            relationship.source_id,
            relationship.target_id,
            relationship.relationship_id,
            relationship.relationship_type,
            relationship.provenance,
        )

    return graph, item_index


def to_mermaid(graph: nx.MultiDiGraph, root: str, depth: int) -> str:
    """Render a deterministically ordered, undirected neighborhood in Mermaid."""
    if root not in graph:
        raise KeyError(f"graph root {root!r} does not exist")
    if depth < 0:
        raise ValueError("depth must be zero or greater")

    distances = {root: 0}
    pending = deque([root])
    while pending:
        node = pending.popleft()
        if distances[node] == depth:
            continue
        neighbors = set(graph.predecessors(node)) | set(graph.successors(node))
        for neighbor in sorted(neighbors):
            if neighbor not in distances:
                distances[neighbor] = distances[node] + 1
                pending.append(neighbor)

    nodes = sorted(distances)
    node_aliases = {node: f"n{index}" for index, node in enumerate(nodes)}
    included = set(nodes)
    edges = sorted(
        [
            (
                source,
                target,
                key,
                attributes,
            )
            for source, target, key, attributes in graph.edges(
                keys=True, data=True
            )
            if source in included and target in included
        ],
        key=lambda edge: (edge[0], edge[1], edge[2]),
    )

    lines = ["flowchart LR"]
    for node in nodes:
        attributes = graph.nodes[node]
        label = (
            f"{escape(node)}<br/>{escape(str(attributes.get('kind', 'unknown')))}"
        )
        shape = (
            f'(["{label}"])'
            if attributes.get("kind") == "configuration"
            else f'["{label}"]'
        )
        lines.append(f"    {node_aliases[node]}{shape}")
        if attributes.get("exists") is False:
            lines.append(f"    class {node_aliases[node]} missing")

    for source, target, key, attributes in edges:
        label = escape(
            f"{attributes['etype']} | {key} | {attributes['provenance']}", quote=True
        )
        lines.append(
            f'    {node_aliases[source]} -->|"{label}"| {node_aliases[target]}'
        )
    if any(graph.nodes[node].get("exists") is False for node in nodes):
        lines.extend(
            [
                "    classDef missing fill:#fee,stroke:#c00,stroke-dasharray: 4 4",
            ]
        )
    return "\n".join(lines) + "\n"
