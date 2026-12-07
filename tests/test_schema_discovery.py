from schemas.discovery import discover_schema
from pipeline.adapters.oca_performance import OCA_COLUMNS


def test_monthly_activity():
    rows = [{
        "county": "Travis",
        "month": "2025-01",
        "filed": 100,
        "disposed": 90,
    }]

    result = discover_schema(rows)

    assert result["dataset_type"] == "monthly_activity"
    assert result["target_table"] == "court_activity"


def test_court_performance():
    rows = [{
        column: None for column in OCA_COLUMNS
    }]

    result = discover_schema(rows)

    assert result["dataset_type"] == "court_performance"
    assert result["target_table"] == "court_performance"


def test_age_of_cases():
    rows = [{
        "county_name": "Anderson",
        "court_name": "3rd District Court",
        "felony_aoc_disposed_total": 88,
        "felony_active_pending_end_of_period_total": 298,
    }]

    result = discover_schema(rows)

    assert result["dataset_type"] == "age_of_cases"
    assert result["target_table"] == "court_case_aging"


def test_unknown_schema():
    rows = [{
        "department": "Judicial Services",
        "budget": 500000,
        "employees": 25,
    }]

    result = discover_schema(rows)

    assert result["dataset_type"] == "unknown"
    assert result["target_table"] == "raw_dataset_records"


def test_missingness():
    rows = [
        {"value": 100},
        {"value": None},
        {"value": 200},
        {"value": ""},
    ]

    result = discover_schema(rows)
    profile = result["column_profiles"]["value"]

    assert result["row_count"] == 4
    assert profile["missing_count"] == 2
    assert profile["missing_pct"] == 50
    assert profile["inferred_type"] == "integer"


def test_schema_fingerprint():
    a = discover_schema([{"a": 1, "b": 2}])
    b = discover_schema([{"b": 5, "a": 6}])
    c = discover_schema([{"a": 1, "c": 2}])

    assert a["schema_fingerprint"] == b["schema_fingerprint"]
    assert a["schema_fingerprint"] != c["schema_fingerprint"]


def test_source_row_excluded():
    result = discover_schema([{
        "value": 100,
        "__source_row__": 2,
    }])

    assert result["column_count"] == 1
    assert "__source_row__" not in result["columns"]


def test_leading_zero_identifier():
    result = discover_schema([
        {"identifier": "00123"},
        {"identifier": "00456"},
    ])

    assert (
        result["column_profiles"]["identifier"]["inferred_type"]
        == "string"
    )
