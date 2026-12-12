from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import UniqueConstraint, create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import configure_sqlite_connection, create_sqlite_engine
from app.database.models import (
    Base,
    BOMLine,
    Document,
    DocumentRevision,
    DocumentType,
    EntityType,
    EvidenceStatus,
    ImpactFinding,
    Item,
    ItemCategory,
    ItemRevision,
    LifecycleState,
    LinkBasis,
    ReviewerStatus,
    ReviewFunction,
    RevisionNeed,
)
from app.database.seed import seed_database
from app.schemas.plm import BOMLineOut, ItemOut


def test_init_db_rebuilds_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.database import init_db

    engine = create_engine("sqlite:///:memory:")
    event.listen(engine, "connect", configure_sqlite_connection)
    monkeypatch.setattr(init_db, "engine", engine)

    try:
        Base.metadata.create_all(engine)
        init_db.initialize_database()
        assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables)
    finally:
        engine.dispose()


def test_init_db_accepts_database_path(tmp_path) -> None:
    from app.database.init_db import initialize_database

    database_path = tmp_path / "nested" / "initialized.db"
    initialize_database(database_path=database_path)
    engine = create_engine(f"sqlite:///{database_path}")
    event.listen(engine, "connect", configure_sqlite_connection)

    try:
        assert set(inspect(engine).get_table_names()) == set(Base.metadata.tables)
    finally:
        engine.dispose()


def test_path_engine_enables_sqlite_foreign_keys(tmp_path) -> None:
    engine = create_sqlite_engine(tmp_path / "nested" / "foreign-keys.db")
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("PRAGMA foreign_keys")) == 1
    finally:
        engine.dispose()


@pytest.fixture
def session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    event.listen(engine, "connect", configure_sqlite_connection)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def _insert_item_and_revision(session: Session) -> None:
    now = datetime.now(UTC)
    session.add(
        Item(
            item_id="GEARBOX-ASSY-001",
            name="Gearbox assembly",
            category=ItemCategory.ASSEMBLY,
            owner_function="design",
        )
    )
    session.add(
        ItemRevision(
            item_revision_id="GEARBOX-ASSY-001.A",
            item_id="GEARBOX-ASSY-001",
            revision_code="A",
            lifecycle_state=LifecycleState.RELEASED,
            created_at=now,
            released_at=now,
        )
    )
    session.commit()


def test_insert_valid_item_and_revision(session: Session) -> None:
    _insert_item_and_revision(session)
    item = session.get(Item, "GEARBOX-ASSY-001")
    assert item is not None
    assert session.get(ItemRevision, "GEARBOX-ASSY-001.A") is not None
    assert session.scalar(text("PRAGMA foreign_keys")) == 1
    assert ItemOut.model_validate(item).item_id == item.item_id


def test_duplicate_item_revision_code_is_rejected(session: Session) -> None:
    _insert_item_and_revision(session)
    session.add(
        ItemRevision(
            item_revision_id="GEARBOX-ASSY-001.A",
            item_id="GEARBOX-ASSY-001",
            revision_code="A",
            lifecycle_state=LifecycleState.RELEASED,
            created_at=datetime.now(UTC),
            released_at=datetime.now(UTC),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_bom_line_rejects_nonexistent_child_revision(session: Session) -> None:
    _insert_item_and_revision(session)
    session.add(
        BOMLine(
            bom_line_id="BOM-001",
            parent_item_revision_id="GEARBOX-ASSY-001.A",
            child_item_revision_id="GBX-HSG-001.A",
            quantity=Decimal(1),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_bom_line_has_no_duplicate_tuple_unique_constraint() -> None:
    assert not any(
        isinstance(constraint, UniqueConstraint)
        for constraint in BOMLine.__table__.constraints
    )


def test_bom_line_rejects_zero_quantity(session: Session) -> None:
    _insert_item_and_revision(session)
    session.add(
        Item(
            item_id="GBX-HSG-001",
            name="Gearbox housing",
            category=ItemCategory.COMPONENT,
            owner_function="design",
        )
    )
    session.add(
        ItemRevision(
            item_revision_id="GBX-HSG-001.A",
            item_id="GBX-HSG-001",
            revision_code="A",
            lifecycle_state=LifecycleState.RELEASED,
            created_at=datetime.now(UTC),
            released_at=datetime.now(UTC),
        )
    )
    session.commit()
    session.add(
        BOMLine(
            bom_line_id="BOM-001",
            parent_item_revision_id="GEARBOX-ASSY-001.A",
            child_item_revision_id="GBX-HSG-001.A",
            quantity=Decimal(0),
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


@pytest.mark.parametrize("quantity", [Decimal(0), Decimal(-1)])
def test_bom_line_read_model_allows_invalid_quantity_for_validation(
    quantity: Decimal,
) -> None:
    row = BOMLineOut(
        bom_line_id="BOM-001",
        parent_item_revision_id="GEARBOX-ASSY-001.A",
        child_item_revision_id="GBX-HSG-001.A",
        quantity=quantity,
    )

    assert row.quantity == quantity


def test_released_document_revision_may_omit_issue_date(session: Session) -> None:
    session.add(
        Document(
            document_id="CAD-HSG-001",
            title="Housing model",
            document_type=DocumentType.CAD,
            owner_function="design",
        )
    )
    session.add(
        DocumentRevision(
            document_revision_id="CAD-HSG-001.A",
            document_id="CAD-HSG-001",
            revision_code="A",
            lifecycle_state=LifecycleState.RELEASED,
        )
    )
    session.commit()
    assert session.get(DocumentRevision, "CAD-HSG-001.A") is not None


def test_document_type_must_match_document_id_prefix(session: Session) -> None:
    session.add(
        Document(
            document_id="DRW-HSG-001",
            title="Housing drawing",
            document_type=DocumentType.CAD,
            owner_function="design",
        )
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_impact_finding_id_is_ecr_scoped_in_database(tmp_path) -> None:
    engine = create_sqlite_engine(tmp_path / "impact-finding.db")
    seed_database(database_engine=engine)
    try:
        with Session(engine) as db:
            finding_fields = {
                "ecr_id": "ECR-024",
                "target_record_type": EntityType.DOCUMENT_REVISION,
                "target_record_id": "CAD-HSG-001.B",
                "link_basis": LinkBasis.DIRECT,
                "revision_need": RevisionNeed.CONFIRMED,
                "reviewer_function": ReviewFunction.DESIGN,
                "relationship_path": [],
                "rationale": "The controlled CAD record requires review.",
                "evidence_refs": [],
                "evidence_status": EvidenceStatus.VERIFIED_STRUCTURED_LINK,
                "reviewer_status": ReviewerStatus.PENDING,
            }
            db.add(ImpactFinding(finding_id="ECR-024-F001", **finding_fields))
            db.commit()
            db.add(ImpactFinding(finding_id="IF-001", **finding_fields))
            with pytest.raises(IntegrityError):
                db.commit()
    finally:
        engine.dispose()


def test_item_read_model_rejects_malformed_id() -> None:
    with pytest.raises(ValidationError):
        ItemOut(
            item_id="gbx_hsg_1",
            name="Malformed",
            category="component",
            owner_function="design",
        )
