from dataclasses import dataclass
from typing import Callable

from pipeline.adapters.oca_performance import is_oca_schema


@dataclass(frozen=True)
class SchemaDefinition:
    name: str
    version: str
    table_name: str
    detector: Callable
    analytics: tuple[str, ...]


def is_monthly_activity(columns):
    return {
        "county",
        "month",
        "filed",
        "disposed",
    }.issubset(columns)


def is_age_of_cases(columns):
    return {
        "county_name",
        "court_name",
        "felony_aoc_disposed_total",
        "felony_active_pending_end_of_period_total",
    }.issubset(columns)


REGISTRY = {
    "court_performance": SchemaDefinition(
        name="court_performance",
        version="1.0",
        table_name="court_performance",
        detector=is_oca_schema,
        analytics=(
            "descriptive",
            "missingness",
            "reconciliation",
            "benchmark_impact",
            "regional_analysis",
        ),
    ),
    "age_of_cases": SchemaDefinition(
        name="age_of_cases",
        version="1.0",
        table_name="court_case_aging",
        detector=is_age_of_cases,
        analytics=(
            "descriptive",
            "missingness",
            "age_bucket_reconciliation",
            "case_aging",
            "backlog_risk",
        ),
    ),
    "monthly_activity": SchemaDefinition(
        name="monthly_activity",
        version="1.0",
        table_name="court_activity",
        detector=is_monthly_activity,
        analytics=(
            "descriptive",
            "missingness",
            "timeseries",
            "anomaly_detection",
        ),
    ),
}


def detect_schema(columns):
    columns = set(columns)

    matches = [
        schema
        for schema in REGISTRY.values()
        if schema.detector(columns)
    ]

    if len(matches) > 1:
        raise ValueError(
            "Ambiguous schema: "
            + ", ".join(s.name for s in matches)
        )

    return matches[0] if matches else None
