from datetime import datetime, timezone

from app.models import (
    CourtPerformance,
    ValidationReport,
    InvestigationItem
)

from pipeline.validation import validate_dataset
from intelligence.prioritization import prioritize_records


from intelligence.configuration import (
    configuration_hash,
    performance_configuration
)


VALIDATION_VERSION = "1.0.0"


def persist_validation(
    db,
    run_id,
    tolerance=0.005,
    benchmark=0.90
):

    config = performance_configuration(
        tolerance=tolerance,
        benchmark=benchmark
    )

    digest = configuration_hash(config)

    existing = (
        db.query(ValidationReport)
        .filter_by(
            run_id=run_id,
            validation_version=VALIDATION_VERSION,
            report_type="court_performance",
            configuration_hash=digest
        )
        .first()
    )

    if existing:
        return existing

    records = (
        db.query(CourtPerformance)
        .filter_by(run_id=run_id)
        .order_by(CourtPerformance.source_row)
        .all()
    )

    if not records:
        raise ValueError(
            "No OCA performance records found."
        )

    report = validate_dataset(
        records,
        tolerance=tolerance,
        benchmark=benchmark
    )

    queue = prioritize_records(
        report["reconciliation"]["records"]
    )

    report["decision_support"] = {
        "investigation_records": len(queue),

        "high_priority": sum(
            item["priority"] == "high"
            for item in queue
        ),

        "medium_priority": sum(
            item["priority"] == "medium"
            for item in queue
        ),

        "review_required": sum(
            item["priority"] == "review"
            for item in queue
        )
    }

    validation = ValidationReport(
        run_id=run_id,
        validation_version=report["validation_version"],
        report_type="court_performance",
        configuration_hash=digest,
        created_at=datetime.now(
            timezone.utc
        ).isoformat(),
        tolerance=tolerance,
        benchmark=benchmark,
        total_records=len(records),
        report_json=report
    )

    db.add(validation)
    db.flush()

    for item in queue:

        investigation = InvestigationItem(
            report_id=validation.id,
            performance_id=item["performance_id"],
            priority=item["priority"],
            reason=item["reason"],
            recommended_action=item["recommended_action"],
            evidence=item,
            review_status="pending"
        )

        db.add(investigation)

    db.flush()

    return validation
