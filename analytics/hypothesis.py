from scipy.stats import binomtest


def exact_mcnemar(paired_counts):

    b = paired_counts["total_only_match"]
    c = paired_counts["component_only_match"]

    n = sum(paired_counts.values())
    discordant = b + c

    if n == 0:
        p_value = None
    elif discordant == 0:
        p_value = 1.0
    else:
        p_value = float(
            binomtest(
                b,
                discordant,
                p=0.5,
                alternative="two-sided"
            ).pvalue
        )

    return {
        "test": "Exact McNemar Test",
        "paired_records": n,
        "discordant_pairs": discordant,
        "p_value": p_value,
        "alpha": 0.05,
        "reject_null": (
            p_value < 0.05
            if p_value is not None else None
        ),
        "paired_improvement_pp": (
            round(100 * (c - b) / n, 4)
            if n else None
        ),
        "assumptions": [
            "Independent record pairs",
            "Comparable measurement definitions",
            "Meaningful population inference"
        ]
    }
