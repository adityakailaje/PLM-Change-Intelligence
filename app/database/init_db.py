"""Rebuild the SQLite schema from the seed source files."""

from sqlalchemy.engine import Engine

from app.database.connection import engine
from app.database.models import Base


def initialize_database(database_engine: Engine | None = None) -> None:
    target_engine = database_engine if database_engine is not None else engine
    Base.metadata.drop_all(bind=target_engine)
    Base.metadata.create_all(bind=target_engine)


if __name__ == "__main__":
    initialize_database()
