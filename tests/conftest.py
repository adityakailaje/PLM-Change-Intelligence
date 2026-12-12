from __future__ import annotations

from datetime import date
from pathlib import Path

import networkx as nx
import pytest
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.database.defects import load_defects
from app.database.seed import seed_database
from app.graph_engine.builder import build_graph
from app.plm.mock_adapter import MockPLMAdapter
from app.schemas.snapshot import PLMSnapshot

AS_OF = date(2026, 6, 1)


def _load_snapshot_from_db(database_path: Path) -> PLMSnapshot:
    engine = create_sqlite_engine(database_path)
    try:
        adapter = MockPLMAdapter(sessionmaker(bind=engine, expire_on_commit=False))
        return adapter.get_snapshot()
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def clean_database_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database_path = tmp_path_factory.mktemp("plm-clean") / "clean.db"
    seed_database(database_path=database_path)
    return database_path


@pytest.fixture(scope="session")
def defect_database_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    database_path = tmp_path_factory.mktemp("plm-defects") / "defects.db"
    seed_database(database_path=database_path)
    load_defects(database_path)
    return database_path


@pytest.fixture(scope="session")
def clean_db(clean_database_path: Path) -> Path:
    """Session-scoped temporary SQLite database with clean seed data."""
    return clean_database_path


@pytest.fixture(scope="session")
def defect_db(defect_database_path: Path) -> Path:
    """Session-scoped temporary SQLite database with the isolated defect overlay."""
    return defect_database_path


@pytest.fixture(scope="session")
def clean_snapshot(clean_db: Path) -> PLMSnapshot:
    """Read-only PLMSnapshot loaded from the clean temporary database."""
    return _load_snapshot_from_db(clean_db)


@pytest.fixture(scope="session")
def defect_snapshot(defect_db: Path) -> PLMSnapshot:
    """Read-only PLMSnapshot loaded from the defect temporary database."""
    return _load_snapshot_from_db(defect_db)


@pytest.fixture(scope="session")
def clean_graph(clean_snapshot: PLMSnapshot) -> nx.MultiDiGraph:
    """Read-only dependency graph built from the clean snapshot."""
    graph, _ = build_graph(clean_snapshot)
    return graph


@pytest.fixture(scope="session")
def defect_graph(defect_snapshot: PLMSnapshot) -> nx.MultiDiGraph:
    """Read-only dependency graph built from the defect snapshot."""
    graph, _ = build_graph(defect_snapshot)
    return graph
