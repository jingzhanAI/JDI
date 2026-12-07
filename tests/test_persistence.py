import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import (
    PipelineRun,
    SchemaRegistry,
    RawDatasetRecord,
    SourceMetadata
)

from schemas.discovery import discover_schema
from schemas.persistence import register_schema
from metadata.persistence import persist_metadata
from pipeline.raw_storage import (
    persist_raw_records,
    json_safe
)


@pytest.fixture
def db():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def create_run(db):

    run = PipelineRun(
        source="https://www.txcourts.gov/",
        filename="test.xlsx",
        checksum="test-checksum",
        code_version="0.4.0",
        ingested_at="2026-12-07"
    )

    db.add(run)
    db.flush()

    return run


def test_schema_registration(db):

    schema = discover_schema([
        {"department": "A", "budget": 100}
    ])

    entry = register_schema(db, schema)

    assert entry.id is not None
    assert entry.dataset_type == "unknown"
    assert entry.target_table == "raw_dataset_records"


def test_schema_deduplication(db):

    schema = discover_schema([
        {"department": "A", "budget": 100}
    ])

    first = register_schema(db, schema)
    second = register_schema(db, schema)

    assert first.id == second.id
    assert db.query(SchemaRegistry).count() == 1


def test_metadata_persistence(db):

    run = create_run(db)

    metadata = {
        "source_url": run.source,
        "page_title": "Court Statistics",
        "fiscal_year": None,
        "fiscal_year_candidates": [2024, 2025],
        "verification_status": "pending_review"
    }

    entry = persist_metadata(
        db, run.id, metadata
    )

    assert entry.fiscal_year is None
    assert entry.metadata_json[
        "fiscal_year_candidates"
    ] == [2024, 2025]

    assert db.query(SourceMetadata).count() == 1


def test_raw_storage(db):

    run = create_run(db)

    rows = [
        {
            "__source_row__": 5,
            "court": "Court A",
            "cases": 100
        },
        {
            "__source_row__": 6,
            "court": "Court B",
            "cases": None
        }
    ]

    records = persist_raw_records(
        db, run.id, rows
    )

    assert len(records) == 2
    assert records[0].source_row == 5
    assert records[1].raw_record["cases"] is None

    assert "__source_row__" not in (
        records[0].raw_record
    )

    assert db.query(RawDatasetRecord).count() == 2


def test_raw_values_preserved():

    assert json_safe("00123") == "00123"
    assert json_safe("NULL") == "NULL"
    assert json_safe(0) == 0
    assert json_safe(None) is None
    assert json_safe(float("nan")) is None


def test_transaction_rollback(db):

    run = create_run(db)

    schema = discover_schema([
        {"department": "A", "budget": 100}
    ])

    register_schema(db, schema)

    persist_raw_records(
        db,
        run.id,
        [{"department": "A", "budget": 100}]
    )

    db.rollback()

    assert db.query(PipelineRun).count() == 0
    assert db.query(SchemaRegistry).count() == 0
    assert db.query(RawDatasetRecord).count() == 0
