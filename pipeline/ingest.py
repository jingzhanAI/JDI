import argparse
import csv
import codecs
import hashlib
import io
import os
import re
import math

from pathlib import Path
from datetime import datetime, date, timezone
from decimal import Decimal, InvalidOperation

from ml.detection import historical_z

from pipeline.adapters.oca_performance import is_oca_schema
from pipeline.oca_ingest import ingest_oca



SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".xlsx", ".xls"}

REQUIRED_COLUMNS = {
    "county",
    "month",
    "filed",
    "disposed"
}


# ==========================================
# 1. Encoding Detection
# ==========================================

def detect_encoding(raw):

    if raw.startswith(
        (codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)
    ):
        return "utf-32"

    if raw.startswith(
        (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
    ):
        return "utf-16"

    if raw.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"

    try:
        raw.decode("utf-8")
        return "utf-8"

    except UnicodeDecodeError:
        return "cp1252"


# ==========================================
# 2. Column Name Normalization
# ==========================================

def normalize_column(name):

    if name is None:
        return ""

    name = str(name).strip().lower()
    name = name.replace("\ufeff", "")
    name = re.sub(r"[^a-z0-9]+", "_", name)

    return name.strip("_")


def normalize_headers(headers):

    columns = [
        normalize_column(h) for h in headers
    ]

    named = [c for c in columns if c]

    if len(named) != len(set(named)):
        raise ValueError(
            "Duplicate column names detected."
        )

    return columns


# ==========================================
# 3. CSV / TSV Reader
# ==========================================

def read_csv(path):

    raw = path.read_bytes()

    if not raw:
        raise ValueError("Empty file.")

    encoding = detect_encoding(raw)
    text = raw.decode(encoding)

    if "\x00" in text:
        raise ValueError(
            "Unsupported encoding or binary file."
        )

    try:
        dialect = csv.Sniffer().sniff(
            text[:8192],
            delimiters=",\t;|"
        )

        delimiter = dialect.delimiter

    except csv.Error:
        delimiter = (
            "\t" if path.suffix.lower() == ".tsv"
            else ","
        )

    reader = csv.reader(
        io.StringIO(text, newline=""),
        delimiter=delimiter,
        strict=True
    )

    headers = next(reader, None)

    if not headers:
        raise ValueError("No column headers found.")

    columns = normalize_headers(headers)

    print(f"Detected encoding: {encoding}")
    print(f"Detected delimiter: {repr(delimiter)}")
    print(f"Detected columns: {columns}")

    rows = []

    for line_number, values in enumerate(reader, start=2):

        if not any(str(v).strip() for v in values):
            continue

        if len(values) != len(columns):
            raise ValueError(
                f"Row {line_number}: incorrect number "
                "of columns."
            )

        rows.append({**dict(zip(columns, values)), "__source_row__": line_number})

    return rows


# ==========================================
# 4. Excel Reader
# ==========================================


def read_excel(
    path,
    sheet_name=0,
    header_row=1,
    start_col=1,
    end_col=None,
    end_row=None
):

    import pandas as pd

    path = Path(path)

    engine = (
        "openpyxl"
        if path.suffix.lower() == ".xlsx"
        else "xlrd"
    )

    df = pd.read_excel(
        path,
        sheet_name=sheet_name,
        engine=engine,
        header=None,
        dtype=object,
        keep_default_na=False
    )

    if df.empty:
        raise ValueError("Empty Excel worksheet.")

    if not 1 <= header_row <= len(df):
        raise ValueError("Invalid header row.")

    if not 1 <= start_col <= len(df.columns):
        raise ValueError("Invalid start column.")

    if end_col is not None:
        if not start_col <= end_col <= len(df.columns):
            raise ValueError("Invalid end column.")

    if end_row is not None:
        if not header_row < end_row <= len(df):
            raise ValueError("Invalid end row.")

    df = df.iloc[
        header_row - 1:end_row,
        start_col - 1:end_col
    ].copy()

    headers = df.iloc[0].tolist()
    data = df.iloc[1:].copy()

    selected = []
    columns = []
    used = set()

    for position, header in enumerate(headers):

        values = data.iloc[:, position].tolist()

        empty_column = all(
            is_missing(v) for v in values
        )

        if is_missing(header) and empty_column:
            continue

        name = (
            ""
            if is_missing(header)
            else normalize_column(header)
        )

        if not name:
            name = (
                f"unnamed_column_{start_col + position}"
            )

        if name in used:
            raise ValueError(
                f"Duplicate normalized column: {name}. "
                "Select a single table region."
            )

        used.add(name)
        selected.append(position)
        columns.append(name)

    if not columns:
        raise ValueError("No usable columns found.")

    data = data.iloc[:, selected].copy()
    data.columns = columns

    rows = []

    for index, row in zip(
        data.index,
        data.to_dict(orient="records")
    ):

        if all(is_missing(v) for v in row.values()):
            continue

        row["__source_row__"] = int(index) + 1

        rows.append(row)

    print(f"Worksheet: {sheet_name}")
    print(f"Header row: {header_row}")
    print(f"Detected columns: {columns}")
    print(f"Excel records: {len(rows)}")

    return rows


# ==========================================
# 5. Universal File Reader
# ==========================================

def read_data(path, excel_options=None):

    path = Path(path)
    extension = path.suffix.lower()

    if not path.exists():
        raise ValueError("File does not exist.")

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    print(f"Reading file: {path.name}")
    print(f"File format: {extension}")

    try:

        if extension in {".csv", ".tsv"}:
            return read_csv(path)

        return read_excel(path, **(excel_options or {}))

    except Exception as exc:
        raise ValueError(
            f"Unable to read {path.name}: {exc}"
        ) from exc


# ==========================================
# 6. Missing Value Detection
# ==========================================

def is_missing(value):

    if value is None:
        return True

    if isinstance(value, float) and math.isnan(value):
        return True

    if isinstance(value, str):
        return value.strip().lower() in {
            "",
            "nan",
            "null",
            "none",
            "n/a",
            "na"
        }

    return False


# ==========================================
# 7. Month Normalization
# ==========================================

def normalize_month(value):

    if is_missing(value):
        raise ValueError("Missing month.")

    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m")

    value = str(value).strip()

    formats = [
        "%Y-%m",
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y/%m",
        "%Y/%m/%d",
        "%m/%Y",
        "%b %Y",
        "%B %Y",
        "%b-%Y",
        "%B-%Y"
    ]

    for fmt in formats:

        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.strftime("%Y-%m")

        except ValueError:
            continue

    raise ValueError(
        f"Invalid month format: {value}"
    )


# ==========================================
# 8. Numeric Normalization
# ==========================================

def normalize_integer(value, column):

    if is_missing(value):
        raise ValueError(
            f"Missing value in {column}."
        )

    if isinstance(value, bool):
        raise ValueError(
            f"Invalid numeric value in {column}."
        )

    value = str(value).strip()

    if "," in value:
        if not re.fullmatch(
            r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?",
            value
        ):
            raise ValueError(
                f"Invalid number in {column}: {value}"
            )

        value = value.replace(",", "")

    try:
        number = Decimal(value)

    except InvalidOperation:
        raise ValueError(
            f"Invalid number in {column}: {value}"
        )

    if not number.is_finite():
        raise ValueError(
            f"Non-finite number in {column}."
        )

    if number != number.to_integral_value():
        raise ValueError(
            f"{column} must be an integer."
        )

    if number < 0:
        raise ValueError(
            f"Negative value in {column}."
        )

    if number > 2147483647:
        raise ValueError(
            f"{column} exceeds database integer limit."
        )

    return int(number)


# ==========================================
# 9. Schema and Data Validation
# ==========================================

def validate(rows):

    seen = set()
    result = []

    for row_number, row in enumerate(rows, start=2):

        try:

            missing_columns = (
                REQUIRED_COLUMNS - set(row.keys())
            )

            if missing_columns:
                raise ValueError(
                    "Missing required columns: "
                    + ", ".join(sorted(missing_columns))
                    + ". Available columns: "
                    + ", ".join(str(k) for k in row.keys())
                )

            if is_missing(row["county"]):
                raise ValueError("Missing county.")

            county = str(row["county"]).strip()

            month = normalize_month(
                row["month"]
            )

            filed = normalize_integer(
                row["filed"], "filed"
            )

            disposed = normalize_integer(
                row["disposed"], "disposed"
            )

            key = (county.casefold(), month)

            if key in seen:
                raise ValueError(
                    f"Duplicate record: {county}, {month}"
                )

            seen.add(key)

            result.append({
                "county": county,
                "month": month,
                "filed": filed,
                "disposed": disposed
            })

        except (ValueError, TypeError, KeyError) as exc:

            raise ValueError(
                f"Data row {row_number}: {exc}"
            ) from exc

    if not result:
        raise ValueError("Empty input.")

    print(f"Validated {len(result)} records.")

    return sorted(
        result,
        key=lambda r: (
            r["county"].casefold(),
            r["month"]
        )
    )


# ==========================================
# 10. Main Data Ingestion Pipeline
# ==========================================

def ingest(path, source):

    from app.database import (
        Base,
        engine,
        SessionLocal
    )

    from app.models import (
        PipelineRun,
        Activity,
        Anomaly
    )

    path = Path(path)

    source = str(source).strip()

    if not source:
        raise ValueError("Data source is required.")

    # Preserve checksum of original file

    digest = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    # Read and validate input

    raw_rows = read_data(path)

    if not raw_rows:
        raise ValueError("Empty input.")

    if is_oca_schema(raw_rows[0].keys()):
        print("Detected schema: OCA Court Performance")
        return ingest_oca(path, source, digest, raw_rows)

    print("Detected schema: Monthly Court Activity")
    rows = validate(raw_rows)


    anomaly_count = 0

    # Database transaction

    with SessionLocal.begin() as db:

        existing = db.query(
            PipelineRun
        ).filter_by(
            checksum=digest
        ).first()

        if existing:
            return "Already imported"

        # Record data provenance

        run = PipelineRun(
            source=source,
            filename=path.name,
            checksum=digest,
            code_version=os.getenv(
                "JDI_VERSION", "0.2.0"
            ),
            ingested_at=datetime.now(
                timezone.utc
            ).isoformat()
        )

        db.add(run)
        db.flush()

        histories = {}

        # Statistical anomaly detection

        for row in rows:

            history = histories.setdefault(
                row["county"].casefold(),
                []
            )

            z = historical_z(
                row["filed"],
                history[-12:]
            )

            record = Activity(
                run_id=run.id,
                **row
            )

            db.add(record)
            db.flush()

            if z is not None and abs(z) > 3:

                db.add(
                    Anomaly(
                        activity_id=record.id,
                        method="historical_z",
                        score=float(z)
                    )
                )

                anomaly_count += 1

            history.append(row["filed"])

    print(f"Imported records: {len(rows)}")
    print(f"Flagged observations: {anomaly_count}")
    print(f"SHA-256: {digest}")

    return (
        f"Imported {len(rows)} records; "
        f"{anomaly_count} flagged observations"
    )


# ==========================================
# 11. Command Line Interface
# ==========================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="JDI Data Ingestion Pipeline"
    )

    parser.add_argument(
        "path",
        type=Path
    )

    parser.add_argument(
        "--source",
        required=True
    )

    args = parser.parse_args()

    print(
        ingest(
            args.path,
            args.source
        )
    )
