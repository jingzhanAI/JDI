const $ = id => document.getElementById(id);

let reports = [];
let selectedReport = null;
let offset = 0;
let reportRequest = 0;
let queueRequest = 0;

const pageSize = 50;

function setText(id, value) {
    $(id).textContent = value ?? "—";
}

function number(value) {
    return value == null
        ? "—"
        : Number(value).toLocaleString();
}

function pct(value) {
    return value == null
        ? "—"
        : Number(value).toFixed(2) + "%";
}

function rate(value) {
    return value == null
        ? "—"
        : pct(Number(value) * 100);
}

function readable(value) {
    return String(value).replaceAll("_", " ");
}

async function getJSON(url, options) {
    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : "Request failed: " + response.status
        );
    }

    return data;
}

function addRow(target, values) {
    const tr = document.createElement("tr");

    for (const value of values) {
        const td = document.createElement("td");
        td.textContent = value ?? "—";
        tr.append(td);
    }

    target.append(tr);
}

function renderList(id, values) {
    const target = $(id);
    target.replaceChildren();

    const items = Array.isArray(values)
        ? values
        : [values];

    for (const value of items) {
        if (value == null) continue;

        const li = document.createElement("li");

        li.textContent = typeof value === "object"
            ? JSON.stringify(value)
            : value;

        target.append(li);
    }
}

function renderTable(id, data) {
    const target = $(id);
    target.replaceChildren();

    if (!data || Object.keys(data).length === 0) {
        target.textContent = "No results available.";
        return;
    }

    const rows = Array.isArray(data)
        ? data
        : Object.entries(data).map(([key, value]) => ({
            item: key,
            ...(value !== null &&
                typeof value === "object" &&
                !Array.isArray(value)
                ? value
                : {value})
        }));

    if (!rows.every(r =>
        r !== null && typeof r === "object")) {
        target.textContent = JSON.stringify(data);
        return;
    }

    const keys = [...new Set(
        rows.flatMap(r => Object.keys(r))
    )];

    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const tr = document.createElement("tr");

    for (const key of keys) {
        const th = document.createElement("th");
        th.textContent = readable(key);
        tr.append(th);
    }

    thead.append(tr);
    table.append(thead);

    const tbody = document.createElement("tbody");

    for (const record of rows) {
        addRow(tbody, keys.map(key => {
            const value = record[key];

            if (value == null) return "—";

            if (typeof value === "object") {
                return JSON.stringify(value);
            }

            if (typeof value === "number" &&
                !Number.isInteger(value)) {
                return Number(value.toPrecision(6));
            }

            return value;
        }));
    }

    table.append(tbody);
    target.append(table);
}

function renderBar(target, label, value, total, color) {
    const wrapper = document.createElement("div");
    wrapper.className = "bar-item";

    const heading = document.createElement("div");
    heading.className = "bar-label";
    heading.textContent = `${label}: ${number(value)}`;

    const track = document.createElement("div");
    track.className = "bar-track";

    const fill = document.createElement("div");
    fill.className = "bar-fill";
    fill.style.background = color;
    fill.style.width = (
        total > 0
            ? Math.min(100, value / total * 100)
            : 0
    ) + "%";

    track.append(fill);
    wrapper.append(heading, track);
    target.append(wrapper);
}

function renderReport(data, metadata) {
    const report = data.report;
    const missing = report.missingness;
    const rec = report.reconciliation;
    const stats = report.hypothesis_testing;
    const decision = report.decision_support;

    setText("total-records", number(report.total_records));
    setText("completeness", pct(missing.complete_rate_pct));
    setText("coverage", pct(rec.conditional_coverage_pct));

    const disagreements = Array.isArray(
        rec.benchmark_disagreements
    )
        ? rec.benchmark_disagreements.length
        : rec.benchmark_disagreements;

    setText(
        "disagreements",
        typeof disagreements === "number"
            ? number(disagreements)
            : "—"
    );

    setText("investigation-count",
        number(decision.investigation_records));

    setText("high-count", number(decision.high_priority));

    renderTable("method-results", rec.methods);
    renderTable("reconciliation-status", rec.status_counts);

    setText("test-name", stats.test);
    setText("paired-records", number(stats.paired_records));

    setText("p-value",
        stats.p_value == null
            ? "—"
            : Number(stats.p_value).toExponential(3));

    setText("improvement",
        stats.paired_improvement_pp == null
            ? "—"
            : Number(stats.paired_improvement_pp)
                .toFixed(2) + " pp");

    setText("test-conclusion",
        stats.reject_null === true
            ? "The paired agreement difference is statistically significant under the stated assumptions."
            : stats.reject_null === false
                ? "The test does not reject the null hypothesis."
                : "No statistical conclusion available.");

    renderList("assumptions", stats.assumptions);

    setText("missing-summary",
        `${number(missing.incomplete_records)} incomplete records; ` +
        `${number(missing.distinct_patterns)} distinct missingness patterns.`);

    renderTable("field-statistics", missing.field_statistics);
    renderTable("missing-patterns", missing.patterns);

    const chart = $("priority-chart");
    chart.replaceChildren();

    renderBar(chart, "High priority",
        decision.high_priority,
        decision.investigation_records, "#b94c48");

    renderBar(chart, "Medium priority",
        decision.medium_priority,
        decision.investigation_records, "#c48c32");

    renderBar(chart, "Review required",
        decision.review_required,
        decision.investigation_records, "#527fa5");

    setText("source", "Source: " + metadata.source);
    setText("filename", "Filename: " + metadata.filename);
    setText("run-id", "Pipeline run: " + data.run_id);
    setText("report-id", "Validation report: " + data.report_id);
    setText("timestamp", "Report created: " + data.created_at);
    setText("version", "Validation version: " +
        report.validation_version);
    setText("checksum", "SHA-256: " + metadata.checksum);

    renderList("limitations", report.limitations);
}

async function loadInvestigations() {
    if (selectedReport == null) return;

    const request = ++queueRequest;
    const reportId = selectedReport;

    const params = new URLSearchParams({
        offset: String(offset),
        limit: String(pageSize)
    });

    const priority = $("priority-filter").value;

    if (priority) params.set("priority", priority);

    try {
        const data = await getJSON(
            `/api/intelligence/reports/${reportId}/investigations?${params}`
        );

        if (request !== queueRequest ||
            reportId !== selectedReport) return;

        const target = $("investigation-rows");
        target.replaceChildren();

        for (const item of data.items) {
            const e = item.evidence || {};

            addRow(target, [
                e.court_name || "Unnamed court",
                e.ajr,
                e.source_row,
                rate(e.published_rate),
                rate(e.total_based_rate),
                rate(e.component_based_rate),
                rate(e.candidate_rate),
                item.priority,
                item.reason,
                item.recommended_action,
                item.review_status
            ]);
        }

        setText("queue-summary",
            `Showing ${data.total ? offset + 1 : 0}–` +
            `${Math.min(offset + data.items.length, data.total)}` +
            ` of ${data.total} investigation items`);

        $("previous-page").disabled = offset === 0;
        $("next-page").disabled =
            offset + pageSize >= data.total;

    } catch (error) {
        if (request === queueRequest) {
            $("investigation-rows").replaceChildren();
            setText("queue-summary", error.message);
        }
    }
}

async function loadReport(reportId) {
    const request = ++reportRequest;
    ++queueRequest;
    selectedReport = Number(reportId);
    offset = 0;

    $("dashboard-status").className = "processing";
    setText("dashboard-status", "Loading validation report...");

    $("investigation-rows").replaceChildren();

    try {
        const data = await getJSON(
            `/api/intelligence/reports/${selectedReport}`
        );

        if (request !== reportRequest) return false;

        const metadata = reports.find(
            r => r.report_id === selectedReport
        );

        renderReport(data, metadata);

        $("dashboard-status").className = "success";
        setText("dashboard-status", "Validation report loaded.");

        await loadInvestigations();
        return true;

    } catch (error) {
        if (request === reportRequest) {
            $("dashboard-status").className = "error";
            setText("dashboard-status", error.message);
        }
        return false;
    }
}

async function load(preferredReport = null) {
    try {
        reports = await getJSON("/api/intelligence/runs");

        const selector = $("dataset");
        selector.replaceChildren();

        for (const report of reports) {
            const option = document.createElement("option");
            option.value = report.report_id;

            option.textContent =
                `${report.filename} | Run ${report.run_id} | ` +
                `${report.total_records} records | ` +
                `${report.created_at}`;

            selector.append(option);
        }

        if (!reports.length) {
            setText("dashboard-status",
                "No OCA validation reports available.");
            return true;
        }

        const chosen = reports.find(
            r => r.report_id === preferredReport
        ) || reports[0];

        selector.value = chosen.report_id;

        return await loadReport(chosen.report_id);

    } catch (error) {
        $("dashboard-status").className = "error";
        setText("dashboard-status", error.message);
        return false;
    }
}

$("dataset").addEventListener("change", event => {
    loadReport(event.target.value);
});

$("priority-filter").addEventListener("change", () => {
    offset = 0;
    loadInvestigations();
});

$("previous-page").addEventListener("click", () => {
    offset = Math.max(0, offset - pageSize);
    loadInvestigations();
});

$("next-page").addEventListener("click", () => {
    offset += pageSize;
    loadInvestigations();
});

$("upload-form").addEventListener("submit", async event => {
    event.preventDefault();

    const button = $("upload-button");
    const status = $("upload-status");

    button.disabled = true;
    status.className = "processing";
    status.textContent = "Running automated data pipeline...";

    try {
        const result = await getJSON("/api/upload", {
            method: "POST",
            body: new FormData(event.target)
        });

        status.className = result.status === "duplicate"
            ? "processing"
            : "success";

        status.textContent = result.message;

        const refreshed = await load(
            result.status === "duplicate"
                ? selectedReport
                : null
        );

        if (!refreshed) {
            status.textContent += " Dashboard refresh failed.";
        }

    } catch (error) {
        status.className = "error";
        status.textContent = error.message;

    } finally {
        button.disabled = false;
    }
});

load();
