from collections import Counter


PERFORMANCE_FIELDS = (
    "added",
    "reactivated",
    "internal_transfers_in",
    "disposed",
    "placed_on_inactive_status",
    "internal_transferred_out",
    "total_incoming_cases",
    "total_outgoing_cases",
    "clearance_rate"
)


def percentage(count, total):
    return round(100 * count / total, 2) if total else None


def missing_pattern(record):
    return "".join(
        "1" if getattr(record, field) is None else "0"
        for field in PERFORMANCE_FIELDS
    )


def analyze_missingness(records):
    records = list(records)
    n = len(records)

    patterns = Counter(
        missing_pattern(record)
        for record in records
    )

    complete_pattern = "0" * len(PERFORMANCE_FIELDS)

    complete = patterns.get(complete_pattern, 0)
    incomplete = n - complete

    field_statistics = []

    for field in PERFORMANCE_FIELDS:
        missing = sum(
            getattr(record, field) is None
            for record in records
        )

        field_statistics.append({
            "field": field,
            "missing_count": missing,
            "observed_count": n - missing,
            "missing_rate_pct": percentage(missing, n)
        })

    pattern_statistics = []

    for pattern, count in sorted(
        patterns.items(),
        key=lambda item: (-item[1], item[0])
    ):
        pattern_statistics.append({
            "pattern": pattern,
            "records": count,
            "percentage": percentage(count, n),
            "missing_fields": [
                field
                for field, indicator in zip(
                    PERFORMANCE_FIELDS, pattern
                )
                if indicator == "1"
            ]
        })

    dominant = next(
        (
            dict(item)
            for item in pattern_statistics
            if item["pattern"] != complete_pattern
        ),
        None
    )

    if dominant is not None:
        dominant["share_of_incomplete_pct"] = percentage(
            dominant["records"], incomplete
        )

    matrix = [
        [
            sum(
                getattr(record, field_a) is None
                and getattr(record, field_b) is None
                for record in records
            )
            for field_b in PERFORMANCE_FIELDS
        ]
        for field_a in PERFORMANCE_FIELDS
    ]

    return {
        "total_records": n,
        "complete_records": complete,
        "incomplete_records": incomplete,
        "complete_rate_pct": percentage(complete, n),
        "distinct_patterns": len(patterns),
        "field_statistics": field_statistics,
        "patterns": pattern_statistics,
        "dominant_missing_pattern": dominant,
        "co_missing_matrix": matrix,
        "fields": list(PERFORMANCE_FIELDS)
    }
