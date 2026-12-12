from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.api.main import app, get_adapter
from app.database.connection import create_sqlite_engine
from app.plm.mock_adapter import MockPLMAdapter


@pytest.fixture
def client_for_db(request, clean_db: Path, defect_db: Path):
    database_path = defect_db if request.param else clean_db
    engine = create_sqlite_engine(database_path)
    app.dependency_overrides[get_adapter] = lambda: MockPLMAdapter(
        sessionmaker(bind=engine, expire_on_commit=False)
    )
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.mark.parametrize(
    ("client_for_db", "expected_minimum"),
    [(False, 0), (True, 1)],
    indirect=["client_for_db"],
)
def test_static_validation_report_covers_clean_and_defect_databases(
    client_for_db, expected_minimum: int
):
    response = client_for_db.get("/validation/static-report?as_of=2026-06-01")
    assert response.status_code == 200
    issues = response.json()["issues"]
    assert len(issues) >= expected_minimum
    if expected_minimum == 0:
        assert issues == []


def test_where_used_all_keeps_default_one_level_and_returns_ancestors(clean_db: Path):
    engine = create_sqlite_engine(clean_db)
    app.dependency_overrides[get_adapter] = lambda: MockPLMAdapter(
        sessionmaker(bind=engine, expire_on_commit=False)
    )
    try:
        with TestClient(app) as client:
            direct = client.get(
                "/items/BEARING-001/where-used", params={"as_of": "2026-06-01"}
            )
            full = client.get(
                "/items/BEARING-001/where-used",
                params={"levels": "all", "as_of": "2026-06-01"},
            )
            missing = client.get("/items/UNKNOWN-999/where-used?levels=all")
        assert direct.status_code == full.status_code == 200
        assert len(full.json()[0]["parents"]) >= len(direct.json()[0]["parents"])
        assert len(full.json()[0]["bom_paths"]) >= len(direct.json()[0]["bom_paths"])
        assert missing.status_code == 404
        assert "suggest" not in missing.text.lower()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
