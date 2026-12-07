def fuse_metadata(metadata):

    result = dict(metadata)

    evidence = {}
    conflicts = []

    def choose(field, candidates):

        available = [
            (value, source)
            for value, source in candidates
            if value is not None
            and value != ""
            and value != "unknown"
        ]

        if not available:
            result[field] = None
            return

        value, source = available[0]

        result[field] = value

        evidence[field] = {
            "value": value,
            "source": source
        }

    choose("resolved_dataset_name", [
        (
            metadata.get("file_dataset_name"),
            "filename"
        ),
        (
            metadata.get("dataset_name"),
            "source_page"
        )
    ])

    choose("resolved_dataset_type", [
        (
            metadata.get("file_dataset_type"),
            "filename"
        ),
        (
            metadata.get("source_dataset_type"),
            "source_url"
        ),
        (
            metadata.get("dataset_type"),
            "file_schema"
        )
    ])

    choose("resolved_fiscal_year", [
        (
            metadata.get("fiscal_year"),
            "verified_metadata"
        ),
        (
            metadata.get("file_fiscal_year"),
            "filename"
        ),
        (
            metadata.get("source_fiscal_year"),
            "source_url_or_title"
        )
    ])

    years = {
        key: metadata[key]
        for key in [
            "fiscal_year",
            "file_fiscal_year",
            "source_fiscal_year"
        ]
        if metadata.get(key) is not None
    }

    if len(set(years.values())) > 1:

        conflicts.append({
            "field": "fiscal_year",
            "candidates": years,
            "status": "requires_review"
        })

        result["resolved_fiscal_year"] = None
        evidence.pop("resolved_fiscal_year", None)

    choose("resolved_reporting_snapshot", [
        (
            metadata.get("file_reporting_snapshot"),
            "filename"
        )
    ])

    workbook = metadata.get("workbook") or {}

    result["worksheet_count"] = workbook.get(
        "sheet_count"
    )

    result["worksheet_names"] = [
        sheet["sheet_name"]
        for sheet in workbook.get("worksheets", [])
    ]

    result["metadata_provenance"] = evidence
    result["metadata_conflicts"] = conflicts
    result["fusion_version"] = "1.0.0"

    return result
