import math

from datetime import date, datetime
from decimal import Decimal

from app.models import RawDatasetRecord


def json_safe(value):

    if value is None:
        return None

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, bool):
        return value

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return value

    if isinstance(value, Decimal):
        if not value.is_finite():
            return None
        return str(value)

    if isinstance(value, str):
        return value

    if isinstance(value, dict):
        return {
            str(k): json_safe(v)
            for k, v in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            json_safe(v)
            for v in value
        ]

    return str(value)


def persist_raw_records(db, run_id, rows):

    records = []

    for position, row in enumerate(rows, start=2):

        source_row = int(
            row.get("__source_row__", position)
        )

        raw = {
            key: json_safe(value)
            for key, value in row.items()
            if key != "__source_row__"
        }

        records.append(
            RawDatasetRecord(
                run_id=run_id,
                source_row=source_row,
                raw_record=raw
            )
        )

    db.add_all(records)
    db.flush()

    return records
