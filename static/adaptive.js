function renderAdaptiveReport(data, metadata) {
    const report = data.report;
    const profile = report.profiling;

    const panel = document.getElementById(
        "adaptive-dashboard"
    );

    panel.replaceChildren();

    function element(tag, text, parent) {
        const node = document.createElement(tag);
        node.textContent = text;
        parent.append(node);
        return node;
    }

    function format(value, digits = 2) {
        if (value == null) return "—";

        if (typeof value === "number") {
            return value.toLocaleString("en-US", {
                maximumFractionDigits: digits
            });
        }

        return String(value);
    }

    function metric(parent, label, value) {
        const card = document.createElement("div");
        card.className = "metric";

        element("span", label, card);
        element("strong", value, card);

        parent.append(card);
    }

    function table(parent, headers, rows) {
        const wrapper = document.createElement("div");
        wrapper.className = "table-scroll";

        const table = document.createElement("table");
        const head = table.createTHead().insertRow();

        for (const header of headers) {
            element("th", header, head);
        }

        const body = table.createTBody();

        for (const values of rows) {
            const row = body.insertRow();

            for (const value of values) {
                element("td", format(value), row);
            }
        }

        wrapper.append(table);
        parent.append(wrapper);
    }

    element("h2", "Universal Statistical Intelligence", panel);

    element(
        "p",
        "Dataset type: " + metadata.dataset_type,
        panel
    );

    if (!profile) {
        element(
            "p",
            "Universal profiling is unavailable for this historical report.",
            panel
        );
        return;
    }

    const metrics = document.createElement("div");
    metrics.className = "stat-grid";

    metric(metrics, "Source records",
        format(profile.total_records));

    metric(metrics, "Columns",
        format(profile.column_count));

    metric(metrics, "Cell completeness",
        format(profile.completeness_pct) + "%");

    metric(metrics, "Missing cells",
        format(profile.missing_cells));

    metric(metrics, "Duplicate rows",
        format(profile.duplicate_rows));

    metric(metrics, "Constant columns",
        format(profile.constant_columns.length));

    panel.append(metrics);

    element("h3", "Column-Level Missingness", panel);

    const columns = Object.entries(
        profile.column_profiles
    ).sort(
        (a, b) => b[1].missing_pct - a[1].missing_pct
    );

    const chart = document.createElement("div");

    for (const [name, p] of columns.slice(0, 10)) {
        renderBar(
            chart,
            name,
            p.missing_count,
            profile.total_records,
            "#c48c32"
        );
    }

    panel.append(chart);

    element("h3", "Column Profiles", panel);

    table(panel, [
        "Column",
        "Inferred type",
        "Missing",
        "Missing %",
        "Non-missing",
        "Unique values"
    ], columns.map(([name, p]) => [
        name,
        p.inferred_type,
        p.missing_count,
        p.missing_pct,
        p.non_missing_count,
        p.unique_count
    ]));

    element("h3", "Numerical Distributions", panel);

    const numeric = columns.filter(
        ([name, p]) => p.numeric_statistics
    );

    table(panel, [
        "Column",
        "Count",
        "Mean",
        "Median",
        "Std. deviation",
        "Minimum",
        "Maximum",
        "Q1",
        "Q3",
        "IQR",
        "Outliers"
    ], numeric.map(([name, p]) => {
        const n = p.numeric_statistics;

        return [
            name,
            n.count,
            n.mean,
            n.median,
            n.std,
            n.min,
            n.max,
            n.q1,
            n.q3,
            n.iqr,
            n.outlier_count
        ];
    }));

    element("h3", "Missingness Patterns", panel);

    element(
        "p",
        "1 = missing; 0 = observed. " +
        "Pattern positions follow the report's column order.",
        panel
    );

    table(panel, [
        "Pattern",
        "Records",
        "Percentage"
    ], profile.missingness_patterns.slice(0, 20)
        .map(p => [
            p.pattern,
            p.count,
            p.pct
        ])
    );

    const details = document.createElement("details");

    element("summary", "Missingness pattern column order", details);

    profile.columns.forEach((name, index) => {
        element("p", `${index + 1}. ${name}`, details);
    });

    panel.append(details);

    element("h3", "Adapter Results", panel);

    const adapter = report.adapter_summary || {};

    table(panel, ["Metric", "Value"],
        Object.entries(adapter)
            .filter(([key, value]) =>
                value == null ||
                typeof value !== "object"
            )
    );

    element("h3", "Domain-Specific Analysis", panel);

    const messages = {
        court_performance:
            "See the Court Performance analysis below.",

        age_of_cases:
            "Age bucket reconciliation and backlog analysis are pending.",

        monthly_activity:
            "Detailed time-series visualization is pending.",

        unknown:
            "Business semantics and validation rules require review."
    };

    element(
        "p",
        messages[metadata.dataset_type] ||
            "Domain-specific analysis is unavailable.",
        panel
    );

    element("h3", "Statistical Limitations", panel);

    const list = document.createElement("ul");

    for (const item of report.limitations || []) {
        element("li", item, list);
    }

    panel.append(list);
}
