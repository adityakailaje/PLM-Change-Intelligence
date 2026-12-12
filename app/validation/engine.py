"""Deterministic, snapshot-only validation rules."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from enum import Enum
from pathlib import Path

import networkx as nx
import yaml

from app.graph_engine.traversal import bom_cycles
from app.schemas.snapshot import PLMSnapshot, SnapshotRelationship

DEFAULT_CONFIG_PATH = Path("data/config/validation_rules.yaml")
LIFECYCLE_STATES = {"InWork", "InReview", "Released", "Superseded", "Obsolete"}


class Severity(str, Enum):
    BLOCK = "BLOCK"
    WARN = "WARN"
    INFO = "INFO"


@dataclass(frozen=True)
class Issue:
    rule_id: str
    severity: Severity
    records: tuple[str, ...]
    message: str
    details: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class RuleOptions:
    enabled: bool = True
    severity: Severity | None = None


@dataclass(frozen=True)
class LifecycleSets:
    active_parent_states: frozenset[str] = frozenset({"Released"})
    obsolete_child_states: frozenset[str] = frozenset({"Obsolete"})
    unreleased_child_states: frozenset[str] = frozenset(
        {"InWork", "InReview"}
    )


@dataclass(frozen=True)
class ValidationConfig:
    rules: Mapping[str, RuleOptions] = field(default_factory=dict)
    lifecycle_sets: LifecycleSets = field(default_factory=LifecycleSets)


@dataclass(frozen=True)
class RuleContext:
    snapshot: PLMSnapshot
    graph: nx.MultiDiGraph
    as_of: date
    config: ValidationConfig


RuleFunction = Callable[[RuleContext], Iterable[Issue]]


@dataclass(frozen=True)
class RuleDefinition:
    rule_id: str
    severity: Severity
    evaluate: RuleFunction


RULES: dict[str, RuleDefinition] = {}


def rule(rule_id: str, severity: Severity) -> Callable[[RuleFunction], RuleFunction]:
    """Register a static rule and its default severity."""

    def decorate(function: RuleFunction) -> RuleFunction:
        if rule_id in RULES:
            raise ValueError(f"validation rule {rule_id!r} is already registered")
        RULES[rule_id] = RuleDefinition(rule_id, severity, function)
        return function

    return decorate


def _issue(
    rule_id: str,
    severity: Severity,
    records: Iterable[str],
    message: str,
    details: dict[str, object] | None = None,
) -> Issue:
    return Issue(
        rule_id=rule_id,
        severity=severity,
        records=tuple(sorted(set(records))),
        message=message,
        details=details or {},
    )


def _existing_item_revision(graph: nx.MultiDiGraph, record_id: str) -> bool:
    return (
        record_id in graph
        and graph.nodes[record_id].get("kind") == "item_revision"
        and graph.nodes[record_id].get("exists") is True
    )


@rule("BOM-MISSING-CHILD", Severity.BLOCK)
def bom_missing_child(ctx: RuleContext) -> Iterable[Issue]:
    rule_id = "BOM-MISSING-CHILD"
    for line in sorted(ctx.snapshot.bom_lines, key=lambda row: row.bom_line_id):
        for endpoint_name, record_id in (
            ("parent", line.parent_item_revision_id),
            ("child", line.child_item_revision_id),
        ):
            if not _existing_item_revision(ctx.graph, record_id):
                yield _issue(
                    rule_id,
                    Severity.BLOCK,
                    (
                        line.bom_line_id,
                        line.parent_item_revision_id,
                        line.child_item_revision_id,
                    ),
                    f"BOM line {line.bom_line_id} has a missing {endpoint_name} item revision {record_id}.",
                    {
                        "bom_line_id": line.bom_line_id,
                        "endpoint": endpoint_name,
                        "unresolved_id": record_id,
                        "parent_item_revision_id": line.parent_item_revision_id,
                        "child_item_revision_id": line.child_item_revision_id,
                    },
                )


@rule("BOM-QTY-INVALID", Severity.BLOCK)
def bom_quantity_invalid(ctx: RuleContext) -> Iterable[Issue]:
    rule_id = "BOM-QTY-INVALID"
    for line in sorted(ctx.snapshot.bom_lines, key=lambda row: row.bom_line_id):
        if line.quantity is None or line.quantity <= 0:
            yield _issue(
                rule_id,
                Severity.BLOCK,
                (
                    line.bom_line_id,
                    line.parent_item_revision_id,
                    line.child_item_revision_id,
                ),
                f"BOM line {line.bom_line_id} has invalid quantity {line.quantity!r}.",
                {"bom_line_id": line.bom_line_id, "quantity": line.quantity},
            )


@rule("BOM-DUPLICATE", Severity.WARN)
def bom_duplicate(ctx: RuleContext) -> Iterable[Issue]:
    rule_id = "BOM-DUPLICATE"
    groups: dict[tuple[str, str, str | None], list[str]] = defaultdict(list)
    for line in ctx.snapshot.bom_lines:
        groups[
            (
                line.parent_item_revision_id,
                line.child_item_revision_id,
                line.find_number,
            )
        ].append(line.bom_line_id)

    for (parent_id, child_id, find_number), line_ids in sorted(
        groups.items(),
        key=lambda entry: (
            entry[0][0],
            entry[0][1],
            entry[0][2] is not None,
            entry[0][2] or "",
        ),
    ):
        if len(line_ids) < 2:
            continue
        yield _issue(
            rule_id,
            Severity.WARN,
            (*line_ids, parent_id, child_id),
            f"BOM lines {', '.join(sorted(line_ids))} duplicate parent, child, and find number.",
            {
                "bom_line_ids": sorted(line_ids),
                "parent_item_revision_id": parent_id,
                "child_item_revision_id": child_id,
                "find_number": find_number,
            },
        )


@rule("BOM-CYCLE", Severity.BLOCK)
def bom_cycle(ctx: RuleContext) -> Iterable[Issue]:
    rule_id = "BOM-CYCLE"
    for cycle in bom_cycles(ctx.graph):
        members = set(cycle.members)
        line_ids = sorted(
            str(key)
            for source, target, key, attributes in ctx.graph.edges(
                keys=True, data=True
            )
            if source in members
            and target in members
            and attributes.get("etype") == "contains"
        )
        yield _issue(
            rule_id,
            Severity.BLOCK,
            (*cycle.members, *line_ids),
            f"BOM contains a cycle among {', '.join(cycle.members)}.",
            {
                "members": list(cycle.members),
                "bom_line_ids": line_ids,
                "example": list(cycle.example),
            },
        )


def _relationship_endpoints(
    relationship: SnapshotRelationship,
) -> tuple[tuple[str, str, str], tuple[str, str, str]]:
    source_id = relationship.source_id
    source_kind = (
        "item_revision"
        if relationship.source_item_revision_id is not None
        else "document_revision"
    )
    target_id = relationship.target_id
    target_kind = (
        "document_revision"
        if relationship.target_document_revision_id is not None
        else "supplier"
    )
    return (
        ("source", source_id, source_kind),
        ("target", target_id, target_kind),
    )


@rule("REF-DANGLING", Severity.BLOCK)
def relationship_dangling(ctx: RuleContext) -> Iterable[Issue]:
    rule_id = "REF-DANGLING"
    for relationship in sorted(
        ctx.snapshot.relationships, key=lambda row: row.relationship_id
    ):
        for endpoint_name, record_id, expected_kind in _relationship_endpoints(
            relationship
        ):
            actual_kind = (
                ctx.graph.nodes[record_id].get("kind")
                if record_id in ctx.graph
                else None
            )
            exists = (
                actual_kind == expected_kind
                and ctx.graph.nodes[record_id].get("exists") is True
            )
            if not exists:
                yield _issue(
                    rule_id,
                    Severity.BLOCK,
                    (relationship.relationship_id, record_id),
                    f"Relationship {relationship.relationship_id} has a dangling {endpoint_name} endpoint {record_id}.",
                    {
                        "relationship_id": relationship.relationship_id,
                        "endpoint": endpoint_name,
                        "unresolved_id": record_id,
                        "expected_kind": expected_kind,
                        "actual_kind": actual_kind,
                    },
                )


def _parse_lifecycle_sets(raw: object) -> LifecycleSets:
    if raw is None:
        return LifecycleSets()
    if not isinstance(raw, dict):
        raise TypeError("validation lifecycle_sets must be a mapping")
    allowed = {
        "active_parent_states",
        "obsolete_child_states",
        "unreleased_child_states",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown lifecycle set keys: {sorted(unknown)}")
    parsed: dict[str, frozenset[str]] = {}
    for name in sorted(allowed):
        values = raw.get(name)
        if values is None:
            continue
        if not isinstance(values, list) or not all(
            isinstance(value, str) and value in LIFECYCLE_STATES
            for value in values
        ):
            raise ValueError(f"lifecycle set {name!r} contains invalid states")
        if not values:
            raise ValueError(f"lifecycle set {name!r} must not be empty")
        parsed[name] = frozenset(values)
    defaults = LifecycleSets()
    return LifecycleSets(
        active_parent_states=parsed.get(
            "active_parent_states", defaults.active_parent_states
        ),
        obsolete_child_states=parsed.get(
            "obsolete_child_states", defaults.obsolete_child_states
        ),
        unreleased_child_states=parsed.get(
            "unreleased_child_states", defaults.unreleased_child_states
        ),
    )


def load_validation_config(path: Path = DEFAULT_CONFIG_PATH) -> ValidationConfig:
    """Load enabled flags, severity overrides, and lifecycle sets from YAML."""
    with path.open(encoding="utf-8") as config_file:
        raw = yaml.safe_load(config_file)
    if not isinstance(raw, dict) or set(raw) - {"rules", "lifecycle_sets"}:
        raise ValueError(f"invalid validation config structure in {path}")
    raw_rules = raw.get("rules", {})
    if not isinstance(raw_rules, dict):
        raise TypeError("validation config rules must be a mapping")
    unknown_rules = set(raw_rules) - set(RULES)
    if unknown_rules:
        raise ValueError(f"unknown validation rule IDs: {sorted(unknown_rules)}")
    options: dict[str, RuleOptions] = {}
    for rule_id, values in raw_rules.items():
        if not isinstance(values, dict) or set(values) - {"enabled", "severity"}:
            raise ValueError(f"invalid options for validation rule {rule_id!r}")
        enabled_value = values.get("enabled", True)
        if not isinstance(enabled_value, bool):
            raise TypeError(f"enabled flag for {rule_id!r} must be boolean")
        severity_value = values.get("severity")
        try:
            severity = Severity(severity_value) if severity_value is not None else None
        except ValueError as error:
            raise ValueError(
                f"invalid severity override for validation rule {rule_id!r}"
            ) from error
        options[rule_id] = RuleOptions(enabled_value, severity)
    return ValidationConfig(
        rules=options,
        lifecycle_sets=_parse_lifecycle_sets(raw.get("lifecycle_sets")),
    )


def run_validation(
    ctx: RuleContext, enabled: set[str] | None = None
) -> list[Issue]:
    """Run configured rules and return findings in stable rule/record order."""
    if enabled is not None:
        unknown = enabled - set(RULES)
        if unknown:
            raise ValueError(f"unknown enabled validation rule IDs: {sorted(unknown)}")
    unknown_configured = set(ctx.config.rules) - set(RULES)
    if unknown_configured:
        raise ValueError(
            f"unknown configured validation rule IDs: {sorted(unknown_configured)}"
        )

    issues: list[Issue] = []
    for rule_id in sorted(RULES):
        definition = RULES[rule_id]
        options = ctx.config.rules.get(rule_id, RuleOptions())
        if not options.enabled or (enabled is not None and rule_id not in enabled):
            continue
        effective_severity = options.severity or definition.severity
        issues.extend(
            replace(issue, severity=effective_severity)
            for issue in definition.evaluate(ctx)
        )
    return sorted(issues, key=lambda issue: (issue.rule_id, issue.records))


from app.validation import rules_revision as _rules_revision  # noqa: F401
