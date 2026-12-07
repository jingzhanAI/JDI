from sqlalchemy import insert

from app.models import CourtCaseAging

from pipeline.adapters.oca_performance import (
    parse_count,
    parse_text
)


MONTH_BUCKETS = (
    "3_months_or_less",
    "over_3_to_6_months",
    "over_6_to_12_months",
    "over_12_to_18_months",
    "over_18_months"
)


CASE_BUCKETS = {

    "felony": (
        "90_days_or_less",
        "91_to_180_days",
        "181_to_365_days",
        "over_365_days"
    ),

    "misdemeanor": (
        "30_days_or_less",
        "31_to_60_days",
        "61_to_90_days",
        "over_90_days"
    ),

    "civil": MONTH_BUCKETS,

    "family": MONTH_BUCKETS,

    "probate": MONTH_BUCKETS,

    "juvenile": (
        "30_days_or_less",
        "31_to_90_days",
        "91_to_180_days",
        "over_180_days"
    ),

    "mental_health": (
        "7_days_or_less",
        "8_to_14_days",
        "15_to_21_days",
        "22_to_28_days",
        "over_28_days"
    )
}


STATUS_PREFIXES = {
    "disposed": "aoc_disposed",
    "active_pending_end_of_period":
        "active_pending_end_of_period"
}


def build_metric_mapping():

    mapping = {}

    for case_type, buckets in CASE_BUCKETS.items():

        for status, prefix in STATUS_PREFIXES.items():

            for bucket in (*buckets, "total"):

                column = (
                    f"{case_type}_{prefix}_{bucket}"
                )

                mapping[column] = {
                    "case_type": case_type,
                    "case_status": status,
                    "age_bucket": bucket,
                    "is_total": bucket == "total"
                }

    return mapping


METRIC_MAPPING = build_metric_mapping()

REQUIRED_COLUMNS = {
    "county_name",
    "court_name",
    *METRIC_MAPPING.keys()
}


def validate_columns(columns):

    missing = REQUIRED_COLUMNS - set(columns)

    if missing:
        raise ValueError(
            "Incomplete Age of Cases schema. "
            f"Missing columns: {sorted(missing)}"
        )


def transform_record(raw_record):

    row = raw_record.raw_record

    validate_columns(row.keys())

    county = parse_text(row.get("county_name"))
    court = parse_text(row.get("court_name"))

    records = []
    issues = []

    for column, definition in METRIC_MAPPING.items():

        value = row.get(column)

        try:
            count = parse_count(value)

        except (ValueError, TypeError, ArithmeticError):

            count = None

            issues.append({
                "raw_record_id": raw_record.id,
                "source_row": raw_record.source_row,
                "source_column": column,
                "rule": "invalid_case_count",
                "observed": value,
                "severity": "warning"
            })

        records.append({
            "raw_record_id": raw_record.id,
            "county_name": county,
            "court_name": court,
            "case_type": definition["case_type"],
            "case_status": definition["case_status"],
            "age_bucket": definition["age_bucket"],
            "case_count": count,
            "is_total": definition["is_total"],
            "source_column": column
        })

    return records, issues


def persist_case_aging(db, raw_records):

    batch = []
    issues = []
    inserted = 0

    for raw_record in raw_records:

        records, record_issues = transform_record(
            raw_record
        )

        batch.extend(records)
        issues.extend(record_issues)

        if len(batch) >= 2000:

            db.execute(
                insert(CourtCaseAging),
                batch
            )

            inserted += len(batch)
            batch.clear()

    if batch:

        db.execute(
            insert(CourtCaseAging),
            batch
        )

        inserted += len(batch)

    db.flush()

    return {
        "metric_records": inserted,
        "invalid_count_records": len(issues),
        "issues": issues
    }
