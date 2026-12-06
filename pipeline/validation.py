from analytics.missingness import analyze_missingness
from analytics.reconciliation import analyze_reconciliation
from analytics.hypothesis import exact_mcnemar


def validate_dataset(
    records,
    tolerance=0.005,
    benchmark=0.90
):
    records = list(records)

    missingness = analyze_missingness(records)

    reconciliation = analyze_reconciliation(
        records,
        tolerance=tolerance,
        benchmark=benchmark
    )

    hypothesis = exact_mcnemar(
        reconciliation["paired_counts"]
    )

    return {
        "validation_version": "1.0.0",
        "total_records": len(records),
        "missingness": missingness,
        "reconciliation": reconciliation,
        "hypothesis_testing": hypothesis,
        "limitations": [
            "Formula agreement does not establish source accuracy.",
            "Reconstruction candidates require human review.",
            "Statistical inference depends on test assumptions.",
            "Benchmark and tolerance must match source definitions."
        ]
    }
