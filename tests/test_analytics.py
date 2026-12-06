from types import SimpleNamespace

import pytest

from analytics.missingness import analyze_missingness
from analytics.reconciliation import reconcile_record
from analytics.hypothesis import exact_mcnemar
from pipeline.validation import validate_dataset
from intelligence.prioritization import prioritize_records


def make_record(**changes):
    values = {
        "id": 1,
        "source_row": 2,
        "court_name": "Test Court",
        "ajr": "1",
        "added": 100,
        "reactivated": 0,
        "internal_transfers_in": 0,
        "disposed": 90,
        "placed_on_inactive_status": 0,
        "internal_transferred_out": 0,
        "total_incoming_cases": 100,
        "total_outgoing_cases": 90,
        "clearance_rate": 0.90
    }

    values.update(changes)
    return SimpleNamespace(**values)


def test_complete_record():
    result = reconcile_record(make_record())
    assert result["status"] == "fully_reconciled"


def test_total_discrepancy():
    record = make_record(total_outgoing_cases=50)
    result = reconcile_record(record)

    assert result["status"] == "total_field_discrepancy"
    assert result["benchmark_disagreement"] is True


def test_zero_denominator():
    record = make_record(
        added=0,
        total_incoming_cases=0
    )

    result = reconcile_record(record)

    assert result["total_based_rate"] is None
    assert result["component_based_rate"] is None


def test_missingness():
    record = make_record(
        internal_transfers_in=None,
        internal_transferred_out=None,
        total_incoming_cases=None,
        total_outgoing_cases=None
    )

    result = analyze_missingness([record])

    assert result["patterns"][0]["pattern"] == "001001110"
    assert result["incomplete_records"] == 1


def test_candidate_reconstruction():
    record = make_record(
        internal_transfers_in=None,
        internal_transferred_out=None,
        total_incoming_cases=None,
        total_outgoing_cases=None
    )

    result = reconcile_record(record)

    assert result["status"] == "hypothesis_supported"
    assert result["candidate_rate"] == pytest.approx(0.90)

    # Original source data must remain unchanged.
    assert record.internal_transfers_in is None
    assert record.total_incoming_cases is None


def test_candidate_mismatch():
    record = make_record(
        internal_transfers_in=None,
        internal_transferred_out=None,
        total_incoming_cases=None,
        total_outgoing_cases=None,
        clearance_rate=0.60
    )

    result = reconcile_record(record)

    assert result["candidate_match"] is False
    assert result["status"] == "unresolved_discrepancy"


def test_mcnemar():
    result = exact_mcnemar({
        "both_match": 702,
        "total_only_match": 0,
        "component_only_match": 80,
        "neither_match": 0
    })

    assert result["p_value"] == pytest.approx(
        2 ** -79,
        rel=1e-10,
        abs=0
    )


def test_validation_pipeline():
    result = validate_dataset([make_record()])

    assert result["total_records"] == 1
    assert result["missingness"]["complete_records"] == 1
    assert result["reconciliation"]["direct_matches"] == 1


def test_decision_priority():
    record = make_record(total_outgoing_cases=50)

    result = reconcile_record(record)
    queue = prioritize_records([result])

    assert len(queue) == 1
    assert queue[0]["priority"] == "high"


def test_empty_dataset():
    result = validate_dataset([])

    assert result["total_records"] == 0
    assert result["hypothesis_testing"]["p_value"] is None
