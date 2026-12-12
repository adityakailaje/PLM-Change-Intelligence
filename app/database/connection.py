"""SQLite engine and session factory."""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database.models import Base

DATABASE_PATH = Path(os.environ.get("ECIA_DB_PATH", "data/ecia.db"))
DATABASE_URL = URL.create("sqlite", database=str(DATABASE_PATH))
if str(DATABASE_PATH) != ":memory:":
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)


def configure_sqlite_connection(dbapi_connection: sqlite3.Connection, _record: object) -> None:
    """Enable SQLite integrity checks and the REGEXP operator on each connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
    dbapi_connection.create_function(
        "REGEXP",
        2,
        lambda pattern, value: value is not None and re.fullmatch(pattern, value) is not None,
        deterministic=True,
    )


engine: Engine = create_engine(DATABASE_URL)
event.listen(engine, "connect", configure_sqlite_connection)
SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def create_sqlite_engine(database_path: str | Path | None = None) -> Engine:
    path = Path(database_path) if database_path is not None else DATABASE_PATH
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    target_engine = create_engine(URL.create("sqlite", database=str(path)))
    event.listen(target_engine, "connect", configure_sqlite_connection)
    return target_engine


def create_all() -> None:
    """Create all declared tables."""
    Base.metadata.create_all(bind=engine)
