import math
import json

from collections import Counter

import numpy as np

from schemas.discovery import (
    discover_schema,
    is_missing
)

from pipeline.raw_storage import json_safe


def canonical(value):

    return json.dumps(
        json_safe(value),
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False
    )


def numeric_profile(values, multiplier=1.5):

    numbers = []

    for value in values:

        try:
            number = float(value)

            if math.isfinite(number):
                numbers.append(number)

        except (ValueError, TypeError, OverflowError):
            continue

    if not numbers:
        return None

    arr = np.asarray(numbers, dtype=float)

    q1, median, q3 = np.quantile(
        arr, [0.25, 0.5, 0.75]
    )

    iqr = q3 - q1

    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr

    eligible = len(arr) >= 4 and iqr > 0

    outliers = (
        int(np.sum(
            (arr < lower) | (arr > upper)
        ))
        if eligible else None
    )

    return json_safe({
        "count": len(arr),
        "mean": float(np.mean(arr)),
        "median": float(median),
        "std": (
            float(np.std(arr, ddof=1))
            if len(arr) > 1 else None
        ),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "q1": float(q1),
        "q3": float(q3),
        "iqr": float(iqr),
        "lower_fence": float(lower),
        "upper_fence": float(upper),
        "outlier_count": outliers,
        "outlier_pct": (
            100 * outliers / len(arr)
            if eligible else None
        ),
        "outlier_detection_applied": bool(eligible)
    })


def categorical_profile(values):

    frequencies = Counter(
        canonical(value)
        for value in values
    )

    return {
        "unique_count": len(frequencies),
        "top_values": [
            {
                "value": json.loads(value),
                "count": count
            }
            for value, count
            in frequencies.most_common(10)
        ]
    }


def profile_dataset(rows):

    schema = discover_schema(rows)

    columns = schema["columns"]

    total_rows = len(rows)

    profiles = {}

    missing_patterns = Counter()

    row_signatures = Counter()

    for row in rows:

        pattern = "".join(
            "1" if is_missing(row.get(c))
            else "0"
            for c in columns
        )

        missing_patterns[pattern] += 1

        signature = canonical({
            c: row.get(c)
            for c in columns
        })

        row_signatures[signature] += 1

    for column in columns:

        values = [
            row.get(column)
            for row in rows
            if not is_missing(row.get(column))
        ]

        profile = dict(
            schema["column_profiles"][column]
        )

        unique_count = len({
            canonical(value)
            for value in values
        })

        profile["unique_count"] = unique_count

        profile["constant"] = (
            unique_count == 1
        )

        profile["unique_ratio"] = (
            unique_count / len(values)
            if values else None
        )

        inferred = profile["inferred_type"]

        identifier_hint = (
            column == "id"
            or column.endswith("_id")
            or column.endswith("_code")
            or column.endswith("_number")
            or column in {
                "zip", "zipcode", "postal_code"
            }
        )

        profile["identifier_hint"] = identifier_hint

        if (
            inferred in {"integer", "number"}
            and not identifier_hint
        ):

            profile["numeric_statistics"] = (
                numeric_profile(values)
            )

        else:

            profile["categorical_statistics"] = (
                categorical_profile(values)
            )

        profiles[column] = profile

    missing_cells = sum(
        p["missing_count"]
        for p in profiles.values()
    )

    total_cells = total_rows * len(columns)

    return {
        "analytics_type": "generic_profiling",
        "analytics_version": "1.0.0",
        "dataset_type": schema["dataset_type"],
        "total_records": total_rows,
        "column_count": len(columns),
        "columns": columns,
        "column_profiles": profiles,
        "completeness_pct": (
            100 * (total_cells - missing_cells)
            / total_cells
        ),
        "missing_cells": missing_cells,
        "duplicate_rows": sum(
            count - 1
            for count in row_signatures.values()
            if count > 1
        ),
        "constant_columns": [
            c for c, p in profiles.items()
            if p["constant"]
        ],
        "missingness_patterns": [
            {
                "pattern": pattern,
                "count": count,
                "pct": 100 * count / total_rows
            }
            for pattern, count
            in missing_patterns.most_common()
        ],
        "limitations": [
            "Outliers are not confirmed data errors.",
            "Inferred types do not establish semantic meaning.",
            "Identifier detection is heuristic.",
            "Duplicate rows may represent legitimate observations.",
            "Business rules require verified metadata."
        ]
    }
