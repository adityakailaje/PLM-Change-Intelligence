"""Rebuild the SQLite schema from the seed source files."""

import argparse
from pathlib import Path

from sqlalchemy.engine import Engine

from app.database.connection import create_sqlite_engine, engine
from app.database.models import Base


def initialize_database(
    database_engine: Engine | None = None,
    *,
    database_path: str | Path | None = None,
) -> None:
    if database_engine is not None and database_path is not None:
        raise ValueError("provide either database_engine or database_path, not both")
    if database_engine is not None:
        target_engine = database_engine
        owns_engine = False
    elif database_path is not None:
        target_engine = create_sqlite_engine(database_path)
        owns_engine = True
    else:
        target_engine = engine
        owns_engine = False
    try:
        Base.metadata.drop_all(bind=target_engine)
        Base.metadata.create_all(bind=target_engine)
    finally:
        if owns_engine:
            target_engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild the SQLite database schema.")
    parser.add_argument(
        "--database-path",
        type=Path,
        help="SQLite database file path (defaults to ECIA_DB_PATH or data/ecia.db)",
    )
    args = parser.parse_args()
    initialize_database(database_path=args.database_path)


if __name__ == "__main__":
    main()
