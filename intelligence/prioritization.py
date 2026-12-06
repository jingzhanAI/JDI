def prioritize_records(results):

    queue = []

    for record in results:

        status = record["status"]

        if record["benchmark_disagreement"]:
            priority = "high"
            reason = "Benchmark classification disagreement"
            action = (
                "Verify source definitions and reported totals."
            )

        elif status in {
            "total_field_discrepancy",
            "component_field_discrepancy",
            "unresolved_discrepancy"
        }:
            priority = "medium"
            reason = "Metric reconciliation discrepancy"
            action = (
                "Investigate formula and source-field consistency."
            )

        elif status == "hypothesis_supported":
            priority = "review"
            reason = "Conditional reconstruction candidate"
            action = (
                "Confirm missing-field semantics before approval."
            )

        elif status == "insufficient_evidence":
            priority = "review"
            reason = "Insufficient evidence"
            action = (
                "Request additional source information."
            )

        else:
            continue

        queue.append({
            "performance_id": record["performance_id"],
            "source_row": record["source_row"],
            "court_name": record["court_name"],
            "ajr": record["ajr"],
            "priority": priority,
            "reason": reason,
            "recommended_action": action,
            "published_rate": record["published_rate"],
            "total_based_rate": record["total_based_rate"],
            "component_based_rate": record["component_based_rate"],
            "candidate_rate": record["candidate_rate"]
        })

    order = {
        "high": 0,
        "medium": 1,
        "review": 2
    }

    return sorted(
        queue,
        key=lambda item: order[item["priority"]]
    )
