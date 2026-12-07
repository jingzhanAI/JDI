import os
import json

from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])

os.environ["DATABASE_URL"] = url.set(
    database="jdi_reporting_test"
).render_as_string(hide_password=False)

from app.database import SessionLocal

from app.models import (
    PipelineRun,
    RawDatasetRecord,
    CourtCaseAging,
    SourceMetadata,
    ValidationReport
)

from pipeline.orchestrator import ingest_dataset


path = "data/sample/age-of-cases-data.xlsx"

source = (
    "https://www.txcourts.gov/statistics/"
    "district-county-court-level-reporting/"
)

result = ingest_dataset(path, source)

print("\n===== INGESTION RESULT =====")

print(json.dumps(result, indent=2))

run_id = result["run_id"]
report_id = result["report_id"]

assert result["status"] in {
    "success", "duplicate"
}

assert result["dataset_type"] == "age_of_cases"

with SessionLocal() as db:

    run = db.get(PipelineRun, run_id)

    raw_count = (
        db.query(RawDatasetRecord)
        .filter_by(run_id=run_id)
        .count()
    )

    metric_count = (
        db.query(CourtCaseAging)
        .join(
            RawDatasetRecord,
            CourtCaseAging.raw_record_id
            == RawDatasetRecord.id
        )
        .filter(
            RawDatasetRecord.run_id == run_id
        )
        .count()
    )

    metadata_count = (
        db.query(SourceMetadata)
        .filter_by(run_id=run_id)
        .count()
    )

    report = db.get(
        ValidationReport,
        report_id
    )

    assert run.schema_id is not None

    assert raw_count == 1192

    assert metric_count == 92976

    assert metadata_count == 1

    assert report.run_id == run_id

    assert report.report_type == "age_of_cases"

    assert report.benchmark is None

    assert report.tolerance is None

    profile = report.report_json["profiling"]

    assert profile["total_records"] == 1192

    assert profile["column_count"] == 80

    print("\n===== DATABASE VERIFICATION =====")

    print("Run ID:", run_id)
    print("Report ID:", report_id)
    print("Schema ID:", run.schema_id)
    print("Raw records:", raw_count)
    print("Normalized records:", metric_count)
    print("Metadata records:", metadata_count)

    print(
        "Completeness:",
        profile["completeness_pct"]
    )

    print(
        "Missing cells:",
        profile["missing_cells"]
    )

    print(
        "Duplicate rows:",
        profile["duplicate_rows"]
    )

duplicate = ingest_dataset(path, source)

assert duplicate["status"] == "duplicate"

assert duplicate["run_id"] == run_id

assert duplicate["report_id"] == report_id

print("\nPASS: Sequential duplicate protection")

print("PASS: Age of Cases end-to-end ingestion")
