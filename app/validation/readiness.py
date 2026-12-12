"""Scoped ECO readiness checks combining validation issues and impact scope."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.schemas.impact import ImpactReport
from app.validation.engine import Issue, Severity


@dataclass(frozen=True)
class ReadinessResult:
    ready: bool
    blocked: bool
    scope: tuple[str, ...]
    blocking_issues: tuple[Issue, ...]
    warning_issues: tuple[Issue, ...]
    info_issues: tuple[Issue, ...]


def scope_from_impact(
    impact_report: ImpactReport,
    *,
    target_id: str | None = None,
    extra_records: Iterable[str] = (),
) -> frozenset[str]:
    """Collect the target, where-used records, linked records, and refs from a report."""
    scoped: set[str] = set(extra_records)
    if target_id is not None:
        scoped.add(target_id)
    for finding in impact_report.findings:
        scoped.add(finding.target_id)
        scoped.update(finding.evidence_refs)
        for path in finding.paths:
            for step in path:
                scoped.add(step.node)
                if step.edge_key:
                    scoped.add(step.edge_key)
    return frozenset(scoped)


def readiness(
    issues: Iterable[Issue],
    scope: ImpactReport | Iterable[str],
    *,
    target_id: str | None = None,
) -> ReadinessResult:
    """Evaluate ECO readiness: blocked iff any BLOCK issue intersects the scope."""
    scope_set = (
        scope_from_impact(scope, target_id=target_id)
        if isinstance(scope, ImpactReport)
        else frozenset(scope) | ({target_id} if target_id is not None else set())
    )
    scoped_issues = sorted(
        (issue for issue in issues if set(issue.records) & scope_set),
        key=lambda issue: (issue.rule_id, issue.records),
    )
    blocking = tuple(
        issue for issue in scoped_issues if issue.severity == Severity.BLOCK
    )
    warnings = tuple(
        issue for issue in scoped_issues if issue.severity == Severity.WARN
    )
    infos = tuple(
        issue for issue in scoped_issues if issue.severity == Severity.INFO
    )
    blocked = bool(blocking)
    return ReadinessResult(
        ready=not blocked,
        blocked=blocked,
        scope=tuple(sorted(scope_set)),
        blocking_issues=blocking,
        warning_issues=warnings,
        info_issues=infos,
    )
