import pytest

from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base

from app.models import (
    PipelineRun,
    RawDatasetRecord,
    CourtCaseAging
)

from pipeline.adapters.oca_age_of_cases import (
    METRIC_MAPPING,
    REQUIRED_COLUMNS,
    validate_columns,
    transform_record,
    persist_case_aging
)


def sample_row():

    row = {
        column: None
        for column in REQUIRED_COLUMNS
    }

    row.update({
        "county_name": "Anderson",
        "court_name": "3rd District Court",
        "felony_aoc_disposed_90_days_or_less": 16,
        "felony_aoc_disposed_91_to_180_days": 17,
        "felony_aoc_disposed_181_to_365_days": 21,
        "felony_aoc_disposed_over_365_days": 34,
        "felony_aoc_disposed_total": 88
    })

    return row


def raw_record(row=None):

    return SimpleNamespace(
        id=1,
        source_row=2,
        raw_record=(
            sample_row() if row is None else row
        )
    )


def test_metric_mapping():

    assert len(METRIC_MAPPING) == 78

    assert len(REQUIRED_COLUMNS) == 80

    assert len({
        v["case_type"]
        for v in METRIC_MAPPING.values()
    }) == 7

    assert sum(
        v["is_total"]
        for v in METRIC_MAPPING.values()
    ) == 14


def test_schema_validation():

    validate_columns(REQUIRED_COLUMNS)

    with pytest.raises(ValueError):
        validate_columns({"county_name", "court_name"})


def test_long_format_conversion():

    records, issues = transform_record(raw_record())

    assert len(records) == 78
    assert len(issues) == 0

    assert all(
        r["raw_record_id"] == 1
        for r in records
    )


def test_case_count_reconciliation():

    records, _ = transform_record(raw_record())

    felony = [
        r for r in records
        if r["case_type"] == "felony"
        and r["case_status"] == "disposed"
    ]

    total = next(
        r["case_count"]
        for r in felony
        if r["is_total"]
    )

    bucket_sum = sum(
        r["case_count"]
        for r in felony
        if not r["is_total"]
    )

    assert total == 88
    assert bucket_sum == total


def test_missing_and_zero():

    row = sample_row()

    row["felony_aoc_disposed_90_days_or_less"] = 0

    row["felony_aoc_disposed_91_to_180_days"] = "NULL"

    records, issues = transform_record(raw_record(row))

    values = {
        r["source_column"]: r["case_count"]
        for r in records
    }

    assert values[
        "felony_aoc_disposed_90_days_or_less"
    ] == 0

    assert values[
        "felony_aoc_disposed_91_to_180_days"
    ] is None

    assert len(issues) == 0


def test_invalid_counts():

    row = sample_row()

    row["felony_aoc_disposed_90_days_or_less"] = -1

    row["felony_aoc_disposed_91_to_180_days"] = "invalid"

    row["felony_aoc_disposed_181_to_365_days"] = 1.5

    records, issues = transform_record(raw_record(row))

    assert len(records) == 78
    assert len(issues) == 3


def test_source_lineage():

    records, _ = transform_record(raw_record())

    assert all(
        r["source_column"] in METRIC_MAPPING
        for r in records
    )

    assert all(
        r["county_name"] == "Anderson"
        for r in records
    )


def test_database_persistence():

    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    try:

        with Session(engine) as db:

            run = PipelineRun(
                source="https://www.txcourts.gov/",
                filename="age-test.xlsx",
                checksum="age-test",
                code_version="0.4.0",
                ingested_at="2026-12-07"
            )

            db.add(run)
            db.flush()

            raw = RawDatasetRecord(
                run_id=run.id,
                source_row=2,
                raw_record=sample_row()
            )

            db.add(raw)
            db.flush()

            result = persist_case_aging(db, [raw])

            assert result["metric_records"] == 78

            assert db.query(CourtCaseAging).count() == 78

            assert db.query(CourtCaseAging).filter_by(
                is_total=True
            ).count() == 14

            db.rollback()

            assert db.query(CourtCaseAging).count() == 0

    finally:

        engine.dispose()
