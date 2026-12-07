from datetime import datetime, timezone

from app.models import ValidationReport

from intelligence.configuration import (
    configuration_hash
)

from pipeline.raw_storage import json_safe


REPORT_VERSION = "1.0.0"


def persist_generic_report(
    db,
    run_id,
    dataset_type,
    profile,
    adapter_result
):

    configuration = {
        "analytics_version": profile["analytics_version"],
        "iqr_multiplier": 1.5,
        "minimum_outlier_sample": 4,
        "zero_iqr_detection": False
    }

    digest = configuration_hash(configuration)

    existing = (
        db.query(ValidationReport)
        .filter_by(
            run_id=run_id,
            report_type=dataset_type,
            validation_version=REPORT_VERSION,
            configuration_hash=digest
        )
        .first()
    )

    if existing:
        return existing

    report = {
        "validation_version": REPORT_VERSION,
        "report_type": dataset_type,
        "dataset_type": dataset_type,
        "total_records": profile["total_records"],
        "configuration": configuration,
        "profiling": profile,
        "adapter_summary": adapter_result,
        "decision_support": {
            "status": "pending_domain_analysis",
            "investigation_records": 0,
            "high_priority": 0,
            "medium_priority": 0,
            "review_required": 0
        },
        "limitations": [
            *profile["limitations"],
            "Domain-specific validation is not yet complete.",
            "Zero investigation items does not imply zero data issues."
        ]
    }

    validation = ValidationReport(
        run_id=run_id,
        report_type=dataset_type,
        validation_version=REPORT_VERSION,
        configuration_hash=digest,
        created_at=datetime.now(
            timezone.utc
        ).isoformat(),
        tolerance=None,
        benchmark=None,
        total_records=profile["total_records"],
        report_json=json_safe(report)
    )

    db.add(validation)
    db.flush()

    return validation
