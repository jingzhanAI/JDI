from pipeline.adapters.oca_performance import (
    is_oca_schema,
    OCA_COLUMNS,
    parse_date,
    parse_count,
    parse_rate,
    transform
)

from pipeline.quality import check_record
from datetime import date
import pytest


def test_schema_detection():
    assert is_oca_schema(OCA_COLUMNS)
    assert not is_oca_schema(
        ["county", "month", "filed", "disposed"]
    )


def test_date():
    assert parse_date("6/29/1985") == date(1985, 6, 29)
    assert parse_date("NA") is None


def test_count():
    assert parse_count("2,074") == 2074
    assert parse_count(None) is None

    with pytest.raises(ValueError):
        parse_count(-10)


def test_clearance_rate():
    assert parse_rate("96.96%") == pytest.approx(0.9696)
    assert parse_rate(1.5) == 1.5


def test_region_forward_fill():
    rows = [
        {"ajr": "1", "court_name": "Court A"},
        {"ajr": None, "court_name": "Court B"}
    ]

    result = transform(rows, "OCA FY-2025")

    assert result[1][0]["ajr"] == "1"
    assert result[1][0]["fiscal_year"] == 2025
    assert result[1][0]["raw_record"]["ajr"] is None


def test_consistency():

    record = {
        "court_name": "Court A",
        "ajr": "1",
        "added": 100,
        "reactivated": 10,
        "internal_transfers_in": 5,
        "total_incoming_cases": 115,
        "disposed": 100,
        "placed_on_inactive_status": 5,
        "internal_transferred_out": 10,
        "total_outgoing_cases": 115,
        "clearance_rate": 1.0
    }

    assert check_record(record) == []

    record["total_incoming_cases"] = 999

    flags = check_record(record)

    assert any(
        f["rule"] == "incoming_consistency"
        for f in flags
    )
