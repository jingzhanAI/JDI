from pipeline.adapters.performance_writer import (
    persist_performance
)

from pipeline.adapters.oca_age_of_cases import (
    persist_case_aging
)

from pipeline.adapters.monthly_activity import (
    persist_monthly_activity
)


def dispatch_adapter(
    db,
    run,
    schema,
    rows,
    raw_records
):

    dataset_type = schema["dataset_type"]

    if dataset_type == "court_performance":

        return persist_performance(
            db,
            run.id,
            rows,
            run.source
        )

    if dataset_type == "age_of_cases":

        return persist_case_aging(
            db,
            raw_records
        )

    if dataset_type == "monthly_activity":

        return persist_monthly_activity(
            db,
            run.id,
            rows
        )

    if dataset_type == "unknown":

        return {
            "typed_records": 0,
            "raw_records": len(raw_records),
            "business_validation": "pending_review"
        }

    raise ValueError(
        f"Unsupported dataset type: {dataset_type}"
    )
