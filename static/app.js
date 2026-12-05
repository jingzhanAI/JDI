function row(id, values) {
    const tr = document.createElement("tr");

    for (const value of values) {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
    }

    document.getElementById(id).append(tr);
}

function setText(id, value) {
    document.getElementById(id).textContent = value;
}

async function load() {
    try {
        const response = await fetch("/api/overview");

        if (!response.ok) {
            throw new Error("Unable to load dashboard.");
        }

        const d = await response.json();

        setText("source", "Source: " + d.source);

        const filed = d.records.reduce(
            (sum, r) => sum + r.filed, 0
        );

        const disposed = d.records.reduce(
            (sum, r) => sum + r.disposed, 0
        );

        setText("total-filed", filed.toLocaleString());
        setText("total-disposed", disposed.toLocaleString());
        setText("total-flags", d.anomalies.length);
        setText("total-records", d.records.length);

        document.getElementById("records").replaceChildren();
        document.getElementById("flags").replaceChildren();

        d.records.forEach(r => {
            row("records", [
                r.county,
                r.month,
                r.filed,
                r.disposed
            ]);
        });

        d.anomalies.forEach(r => {
            row("flags", [
                r.county,
                r.month,
                r.score.toFixed(2)
            ]);
        });

        setText("filename",
            "Filename: " + (d.filename || "N/A"));

        setText("timestamp",
            "Imported at: " + (d.ingested_at || "N/A"));

        setText("version",
            "Pipeline version: " + (d.code_version || "N/A"));

        setText("checksum",
            "SHA-256: " + (d.checksum || "N/A"));

        return true;

    } catch (error) {
        setText("source", error.message);
        return false;
    }
}

const form = document.getElementById("upload-form");
const button = document.getElementById("upload-button");
const status = document.getElementById("upload-status");

form.addEventListener("submit", async function(event) {
    event.preventDefault();

    button.disabled = true;
    status.className = "processing";
    status.textContent = "Running data pipeline...";

    try {
        const formData = new FormData(form);

        const response = await fetch("/api/upload", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof result.detail === "string"
                    ? result.detail
                    : "Upload failed."
            );
        }

        status.className =
            result.status === "duplicate"
                ? "processing"
                : "success";

        status.textContent = result.message;

        const refreshed = await load();

        if (!refreshed) {
            status.textContent +=
                " Dashboard refresh failed.";
        }

    } catch (error) {
        status.className = "error";
        status.textContent = error.message;

    } finally {
        button.disabled = false;
    }
});

load();
