from datetime import datetime, timezone

from app.models import SchemaRegistry


def register_schema(db, schema):

    fingerprint = schema["schema_fingerprint"]

    version = (
        schema.get("schema_version")
        or "discovered-1.0"
    )

    existing = (
        db.query(SchemaRegistry)
        .filter_by(
            schema_fingerprint=fingerprint,
            schema_version=version
        )
        .one_or_none()
    )

    if existing is not None:
        return existing

    entry = SchemaRegistry(
        dataset_type=schema["dataset_type"],
        schema_version=version,
        schema_fingerprint=fingerprint,
        schema_status=schema["schema_status"],
        target_table=schema["target_table"],
        column_count=schema["column_count"],
        columns_json=schema["columns"],
        analytics_json=schema["analytics"],
        created_at=datetime.now(
            timezone.utc
        ).isoformat()
    )

    db.add(entry)
    db.flush()

    return entry
