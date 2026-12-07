async function renderMetadata(runId) {

    const panel = document.getElementById(
        "metadata-dashboard"
    );

    panel.replaceChildren();

    panel.dataset.runId = String(runId);

    function add(tag, value, parent = panel) {

        const node = document.createElement(tag);

        node.textContent = value;

        parent.append(node);

        return node;
    }

    add("h2", "Dataset Metadata Intelligence");

    add("p", "Loading source metadata...");

    try {

        const response = await fetch(
            `/api/intelligence/runs/${runId}/metadata`
        );

        if (!response.ok) {
            throw new Error(
                `Metadata API: ${response.status}`
            );
        }

        const data = await response.json();

        // Prevent an old request from replacing
        // the currently selected dataset.
        if (panel.dataset.runId !== String(runId)) {
            return;
        }

        panel.replaceChildren();

        add("h2", "Dataset Metadata Intelligence");

        const grid = document.createElement("div");

        grid.className = "metadata-grid";

        function metric(label, value) {

            const card = document.createElement("div");

            card.className = "metadata-card";

            add("span", label, card);

            add("strong", value ?? "Not available", card);

            grid.append(card);
        }

        metric(
            "Dataset Name",
            (data.resolved_dataset_name ?? data.file_dataset_name ?? data.dataset_name)
        );

        metric(
            "Fiscal Year",
            (data.metadata_conflicts?.some(c => c.field === 'fiscal_year') ? 'Requires review' : (data.resolved_fiscal_year ?? data.file_fiscal_year ?? data.source_fiscal_year))
        );

        metric(
            "Data Provider",
            data.data_provider
        );

        metric(
            "Dataset Type",
            (data.resolved_dataset_type ?? data.file_dataset_type ?? data.source_dataset_type)
        );

        metric(
            "File Schema Type",
            data.schema_dataset_type
        );

        metric(
            "Source Domain",
            data.source_domain
        );

        metric(
            "Extraction Status",
            data.extraction_status
        );

        metric(
            "Verification Status",
            data.verification_status
        );


        metric(
            "Reporting Snapshot",
            data.resolved_reporting_snapshot
            ?? data.file_reporting_snapshot
        );

        metric(
            "Worksheets",
            data.worksheet_count
            ?? data.workbook?.sheet_count
        );

        panel.append(grid);

        add("h3", "Original Data Source");

        const url = new URL(data.source_url);

        if (["https:", "http:"].includes(url.protocol)) {

            const link = document.createElement("a");

            link.href = url.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";

            link.textContent = data.source_url;

            panel.append(link);
        }

        add("h3", "Official Page Title");

        add(
            "p",
            data.page_title || "Not available"
        );

        add("h3", "Extracted Source Content");

        const passages = data.relevant_content || [];

        if (passages.length) {

            for (const passage of passages) {
                add("p", passage);
            }

        } else {

            add(
                "p",
                "No relevant passages are available. " +
                "Refresh metadata or inspect the embedded dashboard."
            );
        }

        const details = document.createElement("details");

        add("summary", "View extracted webpage text", details);

        add(
            "pre",
            data.page_content || "No stored webpage text.",
            details
        );

        panel.append(details);

        add("h3", "Business Metadata");

        const metricList = [
            ["Reporting period", data.reporting_period],
            ["Benchmark", data.benchmark],
            ["Extraction time", data.extracted_at],
            ["Extraction method", data.extraction_method]
        ];

        for (const [label, value] of metricList) {

            add(
                "p",
                `${label}: ${value ?? "Not available"}`
            );
        }

        add("h3", "Metadata Evidence");

        for (const evidence of data.evidence || []) {

            add(
                "p",
                JSON.stringify(evidence, null, 2)
            );
        }

    } catch (error) {

        if (panel.dataset.runId !== String(runId)) {
            return;
        }

        panel.replaceChildren();

        add("h2", "Dataset Metadata Intelligence");

        add("p", error.message);
    }
}
