from datetime import datetime, timezone
from urllib.error import URLError
from http.client import HTTPException

from metadata.extractor import extract_from_url


def collect_metadata(source, schema):

    try:

        metadata = extract_from_url(
            source,
            schema
        )

        metadata["extraction_status"] = "success"

        return metadata

    except (
        ValueError,
        OSError,
        URLError,
        HTTPException
    ) as exc:

        return {
            "source_url": source,
            "page_title": None,
            "dataset_type": schema["dataset_type"],
            "fiscal_year": None,
            "fiscal_year_candidates": [],
            "reporting_period": None,
            "metric_definitions": [],
            "benchmark": None,
            "business_rules": [],
            "evidence": [],
            "content_sha256": None,
            "extracted_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "extraction_method": "rule_based",
            "extraction_version": "1.0.0",
            "extraction_status": "failed",
            "verification_status": "pending_review",
            "extraction_error": type(exc).__name__
        }
