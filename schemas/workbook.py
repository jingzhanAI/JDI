import pandas as pd

from pathlib import Path


def has_value(value):

    if value is None:
        return False

    if pd.isna(value):
        return False

    return bool(str(value).strip())


def discover_workbook(path):

    path = Path(path)

    engine = (
        "openpyxl"
        if path.suffix.lower() == ".xlsx"
        else "xlrd"
    )

    worksheets = []

    with pd.ExcelFile(path, engine=engine) as workbook:

        for name in workbook.sheet_names:

            df = workbook.parse(
                sheet_name=name,
                header=None,
                dtype=object,
                keep_default_na=False
            )

            candidates = []

            for index in range(min(20, len(df))):

                values = df.iloc[index].tolist()

                populated = [
                    v for v in values
                    if has_value(v)
                ]

                if len(populated) < 2:
                    continue

                text_count = sum(
                    isinstance(v, str)
                    for v in populated
                )

                candidates.append({
                    "row": index + 1,
                    "populated_columns": len(populated),
                    "text_ratio": (
                        text_count / len(populated)
                    ),
                    "values": [
                        str(v) if has_value(v) else None
                        for v in values
                    ]
                })

            worksheets.append({
                "sheet_name": name,
                "rows": len(df),
                "columns": len(df.columns),
                "header_candidates": candidates
            })

    return {
        "filename": path.name,
        "sheet_count": len(worksheets),
        "worksheets": worksheets
    }
