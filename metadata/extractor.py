import re
import hashlib

from datetime import datetime, timezone

from metadata.web_parser import fetch_page


YEAR_PATTERN = re.compile(
    r"\b(?:FY[\s_-]*|Fiscal[\s_-]+Year[\s_-]+)"
    r"(20\d{2})\b",
    re.IGNORECASE,
)


def extract_base_metadata(source_url, page, schema=None):

    title = page.get("title", "")
    text = page.get("text", "")

    evidence = []

    candidates = set()

    for location, content in [
        ("url", source_url),
        ("title", title),
        ("page_text", text),
    ]:

        for match in YEAR_PATTERN.finditer(content):

            year = int(match.group(1))
            candidates.add(year)

            evidence.append({
                "field": "fiscal_year",
                "candidate_value": year,
                "source_url": source_url,
                "location": location,
                "source_text": match.group(0),
                "verification_status": "pending_review",
            })

    years = sorted(candidates)

    return {
        "source_url": source_url,
        "page_title": title,
        "dataset_type": (
            schema.get("dataset_type", "unknown")
            if schema else "unknown"
        ),
        "fiscal_year": None,
        "fiscal_year_candidates": years,
        "reporting_period": None,
        "metric_definitions": [],
        "benchmark": None,
        "business_rules": [],
        "evidence": evidence,
        "content_sha256": hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest(),
        "extracted_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "extraction_method": "rule_based",
        "extraction_version": "1.0.0",
        "verification_status": "pending_review",
    }


def extract_from_url(source_url, schema=None):

    page = fetch_page(source_url)

    return extract_metadata(
        source_url,
        page,
        schema,
    )


from metadata.identification import identify_source
from metadata.content import extract_content


def extract_metadata(source_url, page, schema=None):

    metadata = extract_base_metadata(
        source_url,
        page,
        schema
    )

    identity = identify_source(
        source_url,
        metadata.get("page_title")
    )

    content = extract_content(
        page.get("text", "")
    )

    metadata.update(identity)
    metadata.update(content)

    metadata["metadata_version"] = "2.0.0"

    return metadata
