"""SQLite engine and session factory."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database.models import Base

DATABASE_URL = "sqlite:///data/ecia.db"
Path("data").mkdir(parents=True, exist_ok=True)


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


def create_all() -> None:
    """Create all declared tables."""
    Base.metadata.create_all(bind=engine)
