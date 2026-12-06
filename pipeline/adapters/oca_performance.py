from datetime import datetime, date
from decimal import Decimal
import math
import re


COUNT_FIELDS = [
    "added",
    "disposed",
    "reactivated",
    "placed_on_inactive_status",
    "internal_transfers_in",
    "internal_transferred_out",
    "total_incoming_cases",
    "total_outgoing_cases"
]

OCA_COLUMNS = {
    "ajr",
    "court_name",
    "court_creation_date",
    "date_judge_assumed_role",
    "clearance_rate",
    *COUNT_FIELDS
}


def is_oca_schema(columns):
    return OCA_COLUMNS.issubset(set(columns))


def missing(value):
    if value is None:
        return True

    if isinstance(value, float):
        return math.isnan(value)

    return str(value).strip().lower() in {
        "", "na", "n/a", "nan", "none", "null"
    }


def parse_text(value):
    if missing(value):
        return None
    return str(value).strip()


def parse_date(value):
    if missing(value):
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    for fmt in [
        "%m/%d/%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y-%m-%d %H:%M:%S"
    ]:
        try:
            return datetime.strptime(
                str(value).strip(), fmt
            ).date()
        except ValueError:
            continue

    raise ValueError(f"Invalid date: {value}")


def parse_count(value):
    if missing(value):
        return None

    text = str(value).strip()

    if "," in text:
        if not re.fullmatch(
            r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", text
        ):
            raise ValueError(f"Invalid count: {value}")

        text = text.replace(",", "")

    number = Decimal(text)

    if not number.is_finite():
        raise ValueError("Non-finite count")

    if number != number.to_integral_value():
        raise ValueError("Count must be an integer")

    if number < 0 or number > 2147483647:
        raise ValueError("Count outside valid range")

    return int(number)


def parse_rate(value):
    if missing(value):
        return None

    text = str(value).strip()

    if text.endswith("%"):
        rate = float(text[:-1]) / 100
    else:
        rate = float(text)

    if not math.isfinite(rate) or rate < 0:
        raise ValueError("Invalid clearance rate")

    return rate


def json_safe(value):
    if value is None:
        return None

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)

    if isinstance(value, (str, int, bool)):
        return value

    return str(value)


def fiscal_year_from_source(source):
    match = re.search(
        r"\bfy[\s_-]*(20\d{2})\b",
        source,
        flags=re.IGNORECASE
    )

    return int(match.group(1)) if match else None


def transform(rows, source):

    result = []
    current_ajr = None
    fiscal_year = fiscal_year_from_source(source)

    for position, row in enumerate(rows, start=2):

        source_row = row.get("__source_row__", position)

        raw_record = {
            k: json_safe(v)
            for k, v in row.items()
            if k != "__source_row__"
        }

        flags = []

        raw_ajr = parse_text(row.get("ajr"))

        if raw_ajr is not None:
            current_ajr = raw_ajr

        record = {
            "source_row": source_row,
            "fiscal_year": fiscal_year,
            "ajr": current_ajr,
            "court_name": parse_text(row.get("court_name")),
            "raw_record": raw_record
        }

        if raw_ajr is None and current_ajr is not None:
            flags.append({
                "rule": "ajr_forward_fill",
                "field": "ajr",
                "severity": "info",
                "message": "AJR inferred from preceding group.",
                "observed": None,
                "expected": current_ajr
            })

        parsers = {
            "court_creation_date": parse_date,
            "date_judge_assumed_role": parse_date,
            "clearance_rate": parse_rate,
            **{field: parse_count for field in COUNT_FIELDS}
        }

        for field, parser in parsers.items():
            try:
                record[field] = parser(row.get(field))
            except (ValueError, TypeError, ArithmeticError) as exc:
                record[field] = None

                flags.append({
                    "rule": "invalid_value",
                    "field": field,
                    "severity": "warning",
                    "message": str(exc),
                    "observed": str(row.get(field)),
                    "expected": "Valid field value"
                })

        result.append((record, flags))

    return result
