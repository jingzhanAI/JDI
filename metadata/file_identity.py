import re
from pathlib import Path


MONTHS = {
    "jan": "January",
    "feb": "February",
    "mar": "March",
    "apr": "April",
    "may": "May",
    "jun": "June",
    "jul": "July",
    "aug": "August",
    "sep": "September",
    "oct": "October",
    "nov": "November",
    "dec": "December"
}


def identify_file(filename):

    name = Path(filename).stem.lower()

    # Remove browser-generated copy suffix.
    name = re.sub(r"\s*\(\d+\)$", "", name)

    text = re.sub(r"[-_]+", " ", name)

    result = {
        "filename": filename,
        "file_dataset_type": "unknown",
        "file_dataset_name": None,
        "file_fiscal_year": None,
        "file_reporting_snapshot": None,
        "file_evidence": []
    }

    def assign(field, value, evidence):

        result[field] = value

        result["file_evidence"].append({
            "field": field,
            "value": value,
            "source": "filename",
            "source_text": evidence
        })

    year = re.search(
        r"\bfy\s*(20\d{2}|\d{2})\b",
        text
    )

    if year:

        value = int(year.group(1))

        if value < 100:
            value += 2000

        assign(
            "file_fiscal_year",
            value,
            year.group(0)
        )

    snapshot = re.search(
        r"\b(" + "|".join(MONTHS) +
        r")\s+(20\d{2})\b",
        text
    )

    if snapshot:

        month = MONTHS[snapshot.group(1)]

        assign(
            "file_reporting_snapshot",
            f"{month} {snapshot.group(2)}",
            snapshot.group(0)
        )

    if (
        "judge" in text
        and re.search(r"\b(salary|salaries)\b", text)
    ):

        assign(
            "file_dataset_type",
            "judicial_compensation",
            filename
        )

        assign(
            "file_dataset_name",
            "Judicial Salaries and Supplements",
            filename
        )

    return result
