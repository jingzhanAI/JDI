import re
from urllib.parse import urlparse, unquote


def identify_source(source_url, page_title=None):

    url = urlparse(source_url)
    path = unquote(url.path).lower()

    title = (page_title or "").strip()

    # Remove website navigation prefixes.
    dataset_name = title.split("|")[-1].strip()

    result = {
        "dataset_name": dataset_name or None,
        "source_dataset_type": "unknown",
        "source_fiscal_year": None,
        "data_provider": None,
        "source_domain": url.hostname,
        "source_url": source_url,
        "identification_method": "url_and_page_title"
    }

    if url.hostname not in {
        "txcourts.gov",
        "www.txcourts.gov"
    }:
        return result

    result["data_provider"] = (
        "Texas Office of Court Administration"
    )

    # Prefer explicit year in the source URL.
    year = re.search(
        r"(?:fy|fiscal[-_ ]year)[-_ ]*(20\d{2})",
        path,
        re.IGNORECASE
    )

    if not year:
        year = re.search(
            r"(?:fy|fiscal year)\s*[-:]?\s*(20\d{2})",
            title,
            re.IGNORECASE
        )

    if year:
        result["source_fiscal_year"] = int(
            year.group(1)
        )

    identity_text = f"{path} {title}".lower()

    if (
        "performance-measures" in identity_text
        or "performance measures" in identity_text
    ):
        result["source_dataset_type"] = (
            "court_performance"
        )

        if not dataset_name:
            result["dataset_name"] = (
                "District & County Performance Measures"
            )

    elif (
        "age-of-cases" in identity_text
        or "age of cases" in identity_text
    ):
        result["source_dataset_type"] = "age_of_cases"

        if not dataset_name:
            result["dataset_name"] = "Age of Cases"

    return result
