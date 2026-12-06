from collections import Counter


def check_record(record):

    flags = []

    def flag(rule, field, message,
             observed=None, expected=None,
             severity="warning"):

        flags.append({
            "rule": rule,
            "field": field,
            "severity": severity,
            "message": message,
            "observed": (
                None if observed is None else str(observed)
            ),
            "expected": (
                None if expected is None else str(expected)
            )
        })

    # 1. Missing values

    required_fields = [
        "court_name",
        "ajr",
        "added",
        "disposed",
        "total_incoming_cases",
        "total_outgoing_cases",
        "clearance_rate"
    ]

    for field in required_fields:
        if record.get(field) is None:
            flag(
                "missing_value",
                field,
                f"Missing value in {field}."
            )

    # 2. Incoming cases consistency
    # Candidate formula, pending official verification.

    incoming_fields = [
        "added",
        "reactivated",
        "internal_transfers_in"
    ]

    incoming = record.get("total_incoming_cases")

    if incoming is not None and all(
        record.get(f) is not None
        for f in incoming_fields
    ):
        expected = sum(record[f] for f in incoming_fields)

        if incoming != expected:
            flag(
                "incoming_consistency",
                "total_incoming_cases",
                "Candidate incoming formula mismatch.",
                incoming,
                expected,
                severity="review"
            )

    # 3. Outgoing cases consistency

    outgoing_fields = [
        "disposed",
        "placed_on_inactive_status",
        "internal_transferred_out"
    ]

    outgoing = record.get("total_outgoing_cases")

    if outgoing is not None and all(
        record.get(f) is not None
        for f in outgoing_fields
    ):
        expected = sum(record[f] for f in outgoing_fields)

        if outgoing != expected:
            flag(
                "outgoing_consistency",
                "total_outgoing_cases",
                "Candidate outgoing formula mismatch.",
                outgoing,
                expected,
                severity="review"
            )

    # 4. Clearance rate consistency

    rate = record.get("clearance_rate")

    if (
        incoming is not None
        and incoming > 0
        and outgoing is not None
        and rate is not None
    ):
        expected = outgoing / incoming

        if abs(rate - expected) > 0.005:
            flag(
                "clearance_rate_consistency",
                "clearance_rate",
                "Candidate clearance formula mismatch.",
                round(rate, 6),
                round(expected, 6),
                severity="review"
            )

    # 5. Undefined denominator

    if incoming == 0 and rate is not None:
        flag(
            "zero_denominator",
            "clearance_rate",
            "Review clearance rate with zero incoming cases.",
            rate,
            None,
            severity="review"
        )

    return flags


def check_duplicates(records):

    def key(record):
        return (
            record.get("fiscal_year"),
            record.get("ajr"),
            str(record.get("court_name") or "").casefold()
        )

    counts = Counter(
        key(r) for r in records
        if r.get("court_name")
    )

    result = {}

    for record in records:

        if (
            record.get("court_name")
            and counts[key(record)] > 1
        ):
            result[record["source_row"]] = [{
                "rule": "possible_duplicate_court",
                "field": "court_name",
                "severity": "review",
                "message": "Repeated court name within region and year.",
                "observed": record["court_name"],
                "expected": "Verify reporting granularity"
            }]

    return result
