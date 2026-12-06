from collections import Counter
from math import sqrt


def safe_sum(*values):
    if any(value is None for value in values):
        return None
    return sum(values)


def safe_ratio(numerator, denominator):
    if numerator is None or denominator is None:
        return None
    if denominator <= 0:
        return None
    return numerator / denominator


def compare(published, calculated, tolerance):
    if published is None or calculated is None:
        return None
    return abs(published - calculated) <= tolerance


def reconcile_record(record, tolerance=0.005, benchmark=0.90):

    published = record.clearance_rate

    total_based = safe_ratio(
        record.total_outgoing_cases,
        record.total_incoming_cases
    )

    component_incoming = safe_sum(
        record.added,
        record.reactivated,
        record.internal_transfers_in
    )

    component_outgoing = safe_sum(
        record.disposed,
        record.placed_on_inactive_status,
        record.internal_transferred_out
    )

    component_based = safe_ratio(
        component_outgoing,
        component_incoming
    )

    zero_transfer_eligible = (
        record.internal_transfers_in is None
        and record.internal_transferred_out is None
        and record.total_incoming_cases is None
        and record.total_outgoing_cases is None
        and all(
            value is not None
            for value in (
                record.added,
                record.reactivated,
                record.disposed,
                record.placed_on_inactive_status,
                published
            )
        )
    )

    candidate_incoming = None
    candidate_outgoing = None
    candidate_rate = None

    if zero_transfer_eligible:
        candidate_incoming = safe_sum(
            record.added,
            record.reactivated
        )

        candidate_outgoing = safe_sum(
            record.disposed,
            record.placed_on_inactive_status
        )

        candidate_rate = safe_ratio(
            candidate_outgoing,
            candidate_incoming
        )

    total_match = compare(
        published, total_based, tolerance
    )

    component_match = compare(
        published, component_based, tolerance
    )

    candidate_match = compare(
        published, candidate_rate, tolerance
    )

    if total_match is True and component_match is True:
        status = "fully_reconciled"

    elif total_match is False and component_match is True:
        status = "total_field_discrepancy"

    elif total_match is None and component_match is True:
        status = "component_only_verifiable"

    elif total_match is True and component_match is False:
        status = "component_field_discrepancy"

    elif total_match is True and component_match is None:
        status = "total_only_verifiable"

    elif candidate_match is True:
        status = "hypothesis_supported"

    elif False in (
        total_match, component_match, candidate_match
    ):
        status = "unresolved_discrepancy"

    else:
        status = "insufficient_evidence"

    benchmark_disagreement = (
        published is not None
        and total_based is not None
        and (
            (published >= benchmark)
            != (total_based >= benchmark)
        )
    )

    return {
        "performance_id": record.id,
        "source_row": record.source_row,
        "court_name": record.court_name,
        "ajr": record.ajr,
        "published_rate": published,
        "total_based_rate": total_based,
        "component_based_rate": component_based,
        "candidate_rate": candidate_rate,
        "total_match": total_match,
        "component_match": component_match,
        "candidate_match": candidate_match,
        "candidate_incoming": candidate_incoming,
        "candidate_outgoing": candidate_outgoing,
        "benchmark_disagreement": benchmark_disagreement,
        "status": status
    }


def summarize_method(results, rate_key, match_key):

    comparable = [
        result for result in results
        if result[match_key] is not None
    ]

    n = len(comparable)

    matched = sum(
        result[match_key] is True
        for result in comparable
    )

    errors = [
        abs(
            result["published_rate"] - result[rate_key]
        ) * 100
        for result in comparable
    ]

    return {
        "comparable_records": n,
        "matched_records": matched,
        "mismatched_records": n - matched,
        "match_rate_pct": (
            round(100 * matched / n, 2)
            if n else None
        ),
        "mae_pp": (
            round(sum(errors) / n, 6)
            if n else None
        ),
        "rmse_pp": (
            round(sqrt(sum(e * e for e in errors) / n), 6)
            if n else None
        )
    }


def analyze_reconciliation(
    records, tolerance=0.005, benchmark=0.90
):
    results = [
        reconcile_record(record, tolerance, benchmark)
        for record in records
    ]

    n = len(results)

    paired_counts = {
        "both_match": 0,
        "total_only_match": 0,
        "component_only_match": 0,
        "neither_match": 0
    }

    for result in results:
        total = result["total_match"]
        component = result["component_match"]

        if total is None or component is None:
            continue

        if total and component:
            paired_counts["both_match"] += 1
        elif total:
            paired_counts["total_only_match"] += 1
        elif component:
            paired_counts["component_only_match"] += 1
        else:
            paired_counts["neither_match"] += 1

    direct = sum(
        result["component_match"] is True
        for result in results
    )

    conditional = sum(
        result["candidate_match"] is True
        and result["component_match"] is not True
        for result in results
    )

    return {
        "total_records": n,
        "tolerance": tolerance,
        "benchmark": benchmark,
        "methods": {
            "total_based": summarize_method(
                results,
                "total_based_rate",
                "total_match"
            ),
            "component_based": summarize_method(
                results,
                "component_based_rate",
                "component_match"
            ),
            "zero_transfer": summarize_method(
                results,
                "candidate_rate",
                "candidate_match"
            )
        },
        "status_counts": dict(
            Counter(r["status"] for r in results)
        ),
        "paired_counts": paired_counts,
        "direct_matches": direct,
        "conditional_matches": conditional,
        "conditional_coverage_pct": (
            round(100 * (direct + conditional) / n, 2)
            if n else None
        ),
        "benchmark_disagreements": sum(
            r["benchmark_disagreement"]
            for r in results
        ),
        "records": results
    }
