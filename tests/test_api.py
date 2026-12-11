from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.api.main import app, get_adapter
from app.database.connection import configure_sqlite_connection
from app.database.defects import load_defects
from app.database.seed import seed_database
from app.plm.mock_adapter import MockPLMAdapter

AS_OF = date(2026, 6, 1)


@pytest.fixture
def api_client(tmp_path: Path):
    database_path = tmp_path / "api.db"
    engine = create_engine(f"sqlite:///{database_path}")
    event.listen(engine, "connect", configure_sqlite_connection)
    seed_database(database_engine=engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    app.dependency_overrides[get_adapter] = lambda: MockPLMAdapter(factory)
    with TestClient(app) as client:
        yield client, database_path
    app.dependency_overrides.clear()
    engine.dispose()


def test_health_and_item_routes(api_client) -> None:
    client, _ = api_client

    assert client.get("/health").json() == {"status": "ok"}
    item = client.get("/items/GBX-HSG-001").json()
    revisions = client.get("/items/GBX-HSG-001/revisions").json()

    assert item["name"] == "Gearbox housing"
    assert [revision["revision_code"] for revision in revisions] == ["A", "B"]


def test_bom_endpoint_supports_one_level_and_full_explosion(api_client) -> None:
    client, _ = api_client

    one_level = client.get(
        "/items/GEARBOX-ASSY-001/bom",
        params={"levels": 1, "as_of": AS_OF.isoformat()},
    )
    full = client.get(
        "/items/GEARBOX-ASSY-001/bom",
        params={"levels": "all", "as_of": AS_OF.isoformat()},
    )

    assert one_level.status_code == 200
    assert len(one_level.json()) == 4
    assert full.status_code == 200
    assert len(full.json()) == 66


def test_where_used_endpoint_returns_housing_and_bearing_parents(api_client) -> None:
    client, _ = api_client
    housing = client.get(
        "/items/GBX-HSG-001/where-used", params={"as_of": AS_OF.isoformat()}
    )
    bearing = client.get(
        "/items/BEARING-001/where-used", params={"as_of": AS_OF.isoformat()}
    )

    housing_parents = {
        parent["item_id"] for result in housing.json() for parent in result["parents"]
    }
    bearing_parents = {
        parent["item_id"] for result in bearing.json() for parent in result["parents"]
    }
    assert housing.status_code == 200
    assert housing_parents == {"GEARBOX-ASSY-001", "GEARBOX-ASSY-002"}
    assert bearing.status_code == 200
    assert bearing_parents == {"SA-INSHAFT-001", "SA-OUTSHAFT-001"}


def test_document_endpoint_returns_revision_level_links(api_client) -> None:
    client, _ = api_client
    response = client.get(
        "/items/GBX-HSG-001/documents", params={"as_of": AS_OF.isoformat()}
    )

    assert response.status_code == 200
    assert {record["record_id"] for record in response.json()} == {
        "CAD-HSG-001.B",
        "DRW-HSG-001.B",
        "PP-CAST-001.A",
        "PP-MACH-001.A",
        "FEA-HSG-001.A",
        "IP-HSG-001.A",
        "SPEC-MAT-AL-001.A",
    }


def test_unknown_item_has_structured_404_without_suggestions(api_client) -> None:
    client, _ = api_client
    response = client.get("/items/UNKNOWN-999")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "NOT_FOUND", "message": "Item 'UNKNOWN-999' was not found"}
    }
    assert "suggest" not in response.text.lower()


def test_invalid_bom_levels_are_rejected(api_client) -> None:
    client, _ = api_client
    response = client.get("/items/GEARBOX-ASSY-001/bom", params={"levels": 0})

    assert response.status_code == 422


def test_defect_fixture_bom_returns_conflict_with_cycle_path(api_client) -> None:
    client, database_path = api_client
    load_defects(database_path)

    response = client.get(
        "/items/GEARBOX-ASSY-900/bom",
        params={"levels": "all", "as_of": AS_OF.isoformat()},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "BOM_CYCLE"
    assert response.json()["error"]["cycle_path"] == [
        "SA-FIX-A-900.A",
        "SA-FIX-B-900.A",
        "SA-FIX-A-900.A",
    ]
