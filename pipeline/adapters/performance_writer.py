from app.models import (
    CourtPerformance,
    QualityFlag
)

from pipeline.adapters.oca_performance import transform

from pipeline.quality import (
    check_record,
    check_duplicates
)


def persist_performance(db, run_id, rows, source):

    transformed = transform(rows, source)

    if not transformed:
        raise ValueError("Empty OCA dataset.")

    records = [
        record for record, flags in transformed
    ]

    duplicate_flags = check_duplicates(records)

    flag_count = 0

    for record, adapter_flags in transformed:

        performance = CourtPerformance(
            run_id=run_id,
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

    db.flush()

    return {
        "typed_records": len(records),
        "quality_flags": flag_count
    }
