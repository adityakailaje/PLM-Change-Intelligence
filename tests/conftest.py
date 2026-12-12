from datetime import date
from pathlib import Path

import pytest

from app.database.defects import load_defects
from app.database.seed import seed_database

AS_OF = date(2026, 6, 1)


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
