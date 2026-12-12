"""Shared clean-seed graph setup for impact command-line tools."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import networkx as nx
from sqlalchemy.orm import sessionmaker

from app.database.connection import create_sqlite_engine
from app.database.defects import load_defects
from app.database.seed import seed_database
from app.graph_engine.builder import build_graph
from app.plm.mock_adapter import MockPLMAdapter
from app.schemas.snapshot import PLMSnapshot


@contextmanager
def _seed_graph(*, with_defects: bool) -> Iterator[tuple[PLMSnapshot, nx.MultiDiGraph]]:
    with TemporaryDirectory(prefix="ecia-impact-") as directory:
        database_path = Path(directory) / ("defects.db" if with_defects else "clean.db")
        seed_database(database_path=database_path)
        if with_defects:
            load_defects(database_path)
        engine = create_sqlite_engine(database_path)
        try:
            adapter = MockPLMAdapter(
                sessionmaker(bind=engine, expire_on_commit=False)
            )
            snapshot = adapter.get_snapshot()
            graph, _ = build_graph(snapshot)
            yield snapshot, graph
        finally:
            engine.dispose()


@contextmanager
def clean_seed_graph() -> Iterator[tuple[PLMSnapshot, nx.MultiDiGraph]]:
    """Build the clean snapshot and graph using a temporary SQLite database."""
    with _seed_graph(with_defects=False) as result:
        yield result


@contextmanager
def defect_seed_graph() -> Iterator[tuple[PLMSnapshot, nx.MultiDiGraph]]:
    """Build the defect-overlay snapshot and graph using a temporary SQLite database."""
    with _seed_graph(with_defects=True) as result:
        yield result
