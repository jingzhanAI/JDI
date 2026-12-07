import os
from datetime import datetime, timezone

from pipeline.adapters.oca_performance import transform
from pipeline.quality import check_record, check_duplicates
from intelligence.persistence import persist_validation


def ingest_oca(path, source, digest, raw_rows):

    from app.database import Base, engine, SessionLocal
    from app.models import (
        PipelineRun,
        CourtPerformance,
        QualityFlag
    )

    transformed = transform(raw_rows, source)

    if not transformed:
        raise ValueError("Empty OCA dataset.")

    records = [record for record, flags in transformed]

    duplicate_flags = check_duplicates(records)

    Base.metadata.create_all(engine)

    flag_count = 0

    with SessionLocal.begin() as db:

        existing = db.query(PipelineRun).filter_by(
            checksum=digest
        ).first()

        if existing:
            return "Already imported"

        run = PipelineRun(
            source=source,
            filename=path.name,
            checksum=digest,
            code_version=os.getenv(
                "JDI_VERSION", "0.3.0"
            ),
            ingested_at=datetime.now(
                timezone.utc
            ).isoformat()
        )

        db.add(run)
        db.flush()

        for record, adapter_flags in transformed:

            performance = CourtPerformance(
                run_id=run.id,
                **record
            )

            db.add(performance)
            db.flush()

            flags = (
                adapter_flags
                + check_record(record)
                + duplicate_flags.get(
                    record["source_row"], []
                )
            )

            for item in flags:

                db.add(
                    QualityFlag(
                        performance_id=performance.id,
                        review_status="pending",
                        **item
                    )
                )

                flag_count += 1

        # Automatically generate statistical intelligence.
        validation = persist_validation(db, run.id)

        report_id = validation.id
        investigation_count = validation.report_json[
            "decision_support"
        ]["investigation_records"]


    return (
        f"Imported {len(records)} OCA records; "
        f"{flag_count} quality and lineage flags; "
        f"validation report {report_id}; "
        f"{investigation_count} investigation items"
    )
