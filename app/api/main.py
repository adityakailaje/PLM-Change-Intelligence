"""FastAPI application exposing the read-only mock PLM adapter."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request
from fastapi.responses import JSONResponse

from app.graph_engine.builder import build_graph
from app.graph_engine.traversal import where_used
from app.plm.adapter import PLMAdapter
from app.plm.mock_adapter import (
    BOMCycleError,
    BOMDepthLimitError,
    BOMReferenceError,
    CurrentRevisionConflictError,
    MockPLMAdapter,
    PLMRecordNotFound,
)
from app.schemas.plm import (
    BOMLineOut,
    ItemOut,
    ItemRevisionOut,
    RelatedRecordOut,
    WhereUsedOut,
)
from app.validation.engine import RuleContext, load_validation_config, run_validation

app = FastAPI(title="E-CIA Mock PLM API", version="0.1.0")


def get_adapter() -> PLMAdapter:
    """Dependency hook for application wiring and API tests."""
    return MockPLMAdapter()


AdapterDependency = Annotated[PLMAdapter, Depends(get_adapter)]


@app.exception_handler(PLMRecordNotFound)
async def not_found_handler(_request: Request, exc: PLMRecordNotFound) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": {"code": "NOT_FOUND", "message": str(exc)}},
    )


@app.exception_handler(BOMCycleError)
async def bom_cycle_handler(_request: Request, exc: BOMCycleError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": "BOM_CYCLE",
                "message": str(exc),
                "cycle_path": exc.cycle_path,
            }
        },
    )


@app.exception_handler(CurrentRevisionConflictError)
async def current_revision_conflict_handler(
    _request: Request, exc: CurrentRevisionConflictError
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"error": {"code": "REVISION_CONFLICT", "message": str(exc)}},
    )


@app.exception_handler(BOMDepthLimitError)
async def bom_depth_handler(_request: Request, exc: BOMDepthLimitError) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={"error": {"code": "BOM_DEPTH_LIMIT", "message": str(exc)}},
    )


@app.exception_handler(BOMReferenceError)
async def bom_reference_handler(
    _request: Request, exc: BOMReferenceError
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": "BOM_REFERENCE_MISSING",
                "message": str(exc),
                "missing_revision_ids": exc.missing_revision_ids,
            }
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: str, adapter: AdapterDependency) -> ItemOut:
    return adapter.get_item(item_id)


@app.get("/items/{item_id}/revisions", response_model=list[ItemRevisionOut])
def get_item_revisions(
    item_id: str, adapter: AdapterDependency
) -> list[ItemRevisionOut]:
    return adapter.list_revisions(item_id)


@app.get("/items/{item_id}/bom", response_model=list[BOMLineOut])
def get_item_bom(
    item_id: str,
    adapter: AdapterDependency,
    levels: Annotated[str, Query(pattern=r"^(all|[1-9][0-9]*)$")] = "1",
    as_of: date | None = None,
) -> list[BOMLineOut]:
    revision = adapter.get_revision(item_id, as_of=as_of)
    depth = None if levels == "all" else int(levels)
    return adapter.get_bom(revision.item_revision_id, levels=depth, as_of=as_of)


@app.get("/items/{item_id}/where-used", response_model=list[WhereUsedOut])
def get_item_where_used(
    item_id: str,
    adapter: AdapterDependency,
    levels: Annotated[str, Query(pattern=r"^(all|[1-9][0-9]*)$")] = "1",
    as_of: date | None = None,
) -> list[WhereUsedOut]:
    adapter.get_item(item_id)
    if levels != "all" and levels == "1":
        return adapter.get_where_used(item_id, as_of=as_of)

    snapshot = adapter.get_snapshot()
    graph, _ = build_graph(snapshot)
    analysis_date = as_of or date.today()
    revisions = {
        revision.item_revision_id: revision for revision in snapshot.item_revisions
    }
    lines = {line.bom_line_id: BOMLineOut.model_validate(line) for line in snapshot.bom_lines}
    depth = None if levels == "all" else int(levels)
    results: list[WhereUsedOut] = []
    for revision in sorted(snapshot.item_revisions, key=lambda row: row.item_revision_id):
        if revision.item_id != item_id:
            continue
        paths, ancestors = where_used(
            graph, revision.item_revision_id, as_of=analysis_date,
            max_depth=depth or 20,
        )
        if not paths:
            continue
        results.append(WhereUsedOut(
            item_revision_id=revision.item_revision_id,
            parents=[revisions[node] for node in ancestors if node in revisions],
            bom_paths=[
                [lines[step.edge_key] for step in reversed(path) if step.edge_key in lines]
                for path in paths
                if any(step.edge_key in lines for step in path)
            ],
        ))
    return results


@app.get("/validation/static-report")
def static_validation_report(
    adapter: AdapterDependency, as_of: date | None = None
) -> dict[str, object]:
    snapshot = adapter.get_snapshot()
    graph, _ = build_graph(snapshot)
    issues = run_validation(
        RuleContext(
            snapshot=snapshot,
            graph=graph,
            as_of=as_of or date.today(),
            config=load_validation_config(),
        )
    )
    return {
        "snapshot_hash": snapshot.snapshot_hash,
        "issues": [
            {
                "rule_id": issue.rule_id,
                "severity": issue.severity.value,
                "records": list(issue.records),
                "message": issue.message,
                "details": issue.details,
            }
            for issue in issues
        ],
    }


@app.get("/items/{item_id}/documents", response_model=list[RelatedRecordOut])
def get_item_documents(
    item_id: str,
    adapter: AdapterDependency,
    as_of: date | None = None,
) -> list[RelatedRecordOut]:
    revision = adapter.get_revision(item_id, as_of=as_of)
    return adapter.get_related_documents(revision.item_revision_id)
