import hashlib
import os

from pathlib import Path
from datetime import datetime, timezone

from app.database import SessionLocal

from app.models import (
    PipelineRun,
    ValidationReport
)

from schemas.discovery import discover_schema
from schemas.persistence import register_schema

from metadata.service import collect_metadata
from metadata.persistence import persist_metadata

from pipeline.raw_storage import persist_raw_records
from pipeline.dispatcher import dispatch_adapter

from pipeline.adapters.generic import analyze_generic

from intelligence.persistence import persist_validation

from intelligence.generic_persistence import (
    persist_generic_report
)


def duplicate_result(db, run):

    report = (
        db.query(ValidationReport)
        .filter_by(run_id=run.id)
        .order_by(ValidationReport.id.desc())
        .first()
    )

    return {
        "status": "duplicate",
        "message": "Already imported",
        "filename": run.filename,
        "source": run.source,
        "dataset_type": run.dataset_type or (
            report.report_type if report else None
        ),
        "run_id": run.id,
        "report_id": report.id if report else None,
        "source_records": (
            report.total_records if report else None
        )
    }


def ingest_dataset(path, source, excel_options=None):

    from pipeline.ingest import read_data

    path = Path(path)
    source = source.strip()

    if not source:
        raise ValueError("Data source is required.")

    if not path.is_file():
        raise ValueError("File does not exist.")

    from pipeline.dataset_identity import dataset_checksum

    file_digest = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    digest = dataset_checksum(
        file_digest,
        excel_options
    )

    # Fast duplicate check before external requests.

    with SessionLocal() as db:

        existing = (
            db.query(PipelineRun)
            .filter_by(checksum=digest)
            .first()
        )

        if existing:
            return duplicate_result(db, existing)

    # Read and analyze outside the write transaction.

    rows = (
        read_data(path, excel_options=excel_options)
        if excel_options
        else read_data(path)
    )

    schema = discover_schema(rows)

    dataset_type = schema["dataset_type"]

    profile = analyze_generic(rows)

    metadata = collect_metadata(source, schema)

    from metadata.file_identity import identify_file

    metadata.update(identify_file(path.name))

    metadata["file_checksum"] = file_digest
    metadata["dataset_checksum"] = digest
    metadata["excel_selection"] = excel_options

    if path.suffix.lower() in {".xlsx", ".xls"}:

        from schemas.workbook import discover_workbook

        metadata["workbook"] = discover_workbook(path)



    from metadata.fusion import fuse_metadata

    metadata = fuse_metadata(metadata)

    # One atomic database transaction.

    with SessionLocal.begin() as db:

        existing = (
            db.query(PipelineRun)
            .filter_by(checksum=digest)
            .first()
        )

        if existing:
            return duplicate_result(db, existing)

        registered = register_schema(
            db,
            schema
        )

        run = PipelineRun(
            source=source,
            filename=path.name,
            checksum=digest,
            code_version=os.getenv(
                "JDI_VERSION", "0.5.0"
            ),
            ingested_at=datetime.now(
                timezone.utc
            ).isoformat(),
            dataset_type=dataset_type,
            schema_id=registered.id
        )

        db.add(run)
        db.flush()

        persist_metadata(
            db,
            run.id,
            metadata
        )

        raw_records = persist_raw_records(
            db,
            run.id,
            rows
        )

        adapter_result = dispatch_adapter(
            db,
            run,
            schema,
            rows,
            raw_records
        )

        if dataset_type == "court_performance":

            report = persist_validation(
                db,
                run.id
            )

            report.report_json = {
                **report.report_json,
                "dataset_type": dataset_type,
                "report_type": dataset_type,
                "profiling": profile,
                "adapter_summary": adapter_result
            }

        else:

            report = persist_generic_report(
                db,
                run.id,
                dataset_type,
                profile,
                adapter_result
            )

        db.flush()

        normalized_records = adapter_result.get(
            "metric_records",
            adapter_result.get("typed_records", 0)
        )

        result = {
            "status": "success",
            "message": "Dataset imported successfully",
            "filename": run.filename,
            "source": run.source,
            "dataset_type": dataset_type,
            "run_id": run.id,
            "report_id": report.id,
            "source_records": len(rows),
            "raw_records": len(raw_records),
            "normalized_records": normalized_records,
            "metadata_status": metadata[
                "verification_status"
            ],
            "metadata_extraction_status": metadata[
                "extraction_status"
            ]
        }

    # Return only after successful commit.

    return result
