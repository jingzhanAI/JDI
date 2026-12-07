from datetime import datetime, timezone

from app.models import SourceMetadata


def persist_metadata(db, run_id, metadata):

    entry = SourceMetadata(
        run_id=run_id,
        source_url=metadata["source_url"],
        page_title=metadata.get("page_title"),
        fiscal_year=metadata.get("fiscal_year"),
        content_sha256=metadata.get(
            "content_sha256"
        ),
        extraction_method=metadata.get(
            "extraction_method",
            "unavailable"
        ),
        extraction_version=metadata.get(
            "extraction_version",
            "1.0.0"
        ),
        extracted_at=metadata.get(
            "extracted_at"
        ) or datetime.now(
            timezone.utc
        ).isoformat(),
        verification_status=metadata.get(
            "verification_status",
            "pending_review"
        ),
        metadata_json=metadata
    )

    db.add(entry)
    db.flush()

    return entry
