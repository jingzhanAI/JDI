import hashlib
import json
import math

from datetime import date, datetime
from decimal import Decimal

from schemas.registry import detect_schema


def is_missing(value):
    if value is None:
        return True

    if isinstance(value, float):
        return math.isnan(value)

    if isinstance(value, str):
        return value.strip().lower() in {
            "", "na", "n/a", "null", "none", "nan"
        }

    return False


def infer_value_type(value):
    if isinstance(value, bool):
        return "boolean"

    if isinstance(value, (datetime, date)):
        return "datetime"

    if isinstance(value, int):
        return "integer"

    if isinstance(value, (float, Decimal)):
        if not math.isfinite(float(value)):
            return "string"

        return (
            "integer"
            if value == int(value)
            else "number"
        )

    text = str(value).strip()

    # Preserve identifiers containing leading zeros.
    if text.isdigit() and len(text) > 1 and text.startswith("0"):
        return "string"

    try:
        number = Decimal(text)

        if number.is_finite():
            if number == number.to_integral_value():
                return "integer"

            return "number"

    except (ValueError, ArithmeticError):
        pass

    return "string"


def infer_column_type(values):
    types = {
        infer_value_type(v)
        for v in values
        if not is_missing(v)
    }

    if not types:
        return "unknown"

    if types <= {"integer", "number"}:
        return "number" if "number" in types else "integer"

    if len(types) == 1:
        return next(iter(types))

    return "mixed"


def discover_schema(rows):
    if not rows:
        raise ValueError("Empty dataset.")

    columns = sorted({
        key
        for row in rows
        for key in row
        if key != "__source_row__"
    })

    if not columns or "" in columns:
        raise ValueError("Invalid or unnamed columns.")

    profiles = {}

    for column in columns:
        values = [row.get(column) for row in rows]

        missing = sum(
            is_missing(v) for v in values
        )

        profiles[column] = {
            "inferred_type": infer_column_type(values),
            "missing_count": missing,
            "non_missing_count": len(rows) - missing,
            "missing_pct": round(
                100 * missing / len(rows), 4
            ),
        }

    fingerprint = hashlib.sha256(
        json.dumps(
            columns,
            ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()

    schema = detect_schema(columns)

    return {
        "dataset_type": (
            schema.name if schema else "unknown"
        ),
        "schema_version": (
            schema.version if schema else None
        ),
        "schema_status": (
            "recognized" if schema else "discovered"
        ),
        "schema_fingerprint": fingerprint,
        "target_table": (
            schema.table_name
            if schema
            else "raw_dataset_records"
        ),
        "row_count": len(rows),
        "column_count": len(columns),
        "columns": columns,
        "column_profiles": profiles,
        "analytics": (
            list(schema.analytics)
            if schema
            else [
                "descriptive",
                "missingness",
                "data_profiling",
            ]
        ),
    }
