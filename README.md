# JDI — Judicial Data Intelligence

Independent portfolio project for court-data quality, analytics and intelligent reporting. Not affiliated with Texas OCA.

## 1. Project Overview
JDI ingests monthly aggregate court statistics, validates records, preserves provenance, and flags unusual filing activity for human investigation. An anomaly is not evidence of misconduct or a confirmed data error.

**Starter implementation:** CSV ingestion, validation, SHA-256 provenance, PostgreSQL persistence, historical Z-score flags, FastAPI and a browser dashboard. **Planned:** Isolation Forest, forecasting, authenticated review, LLM reporting, scheduled ingestion and cloud deployment.

## 2. System Architecture
![Target architecture](docs/figures/architecture.svg)

The data pipeline and software CI pipeline are independent. PostgreSQL stores records and flags; SQLAlchemy provides access. See [architecture](docs/architecture.md) and [database design](docs/database-design.md).

## 3. Data Source and Provenance
![Provenance](docs/figures/provenance.svg)

See [data source and provenance](docs/data-source-and-provenance.md). The bundled CSV is synthetic, not official court data.

## 4. Repository Structure
See [repository structure](docs/repository-structure.md).

## Quick start
Install Docker with Compose. From the repository root:

```sh
docker compose up --build -d
docker compose exec app python -m pipeline.ingest data/sample/court_activity.csv --source synthetic-demo
```
Open http://localhost:8000 and http://localhost:8000/docs. Reimporting the same file is skipped. Stop with `docker compose down` (retains database volume). Local demo credentials are not suitable for production.

## Verification
`python -m pytest -q` runs unit tests. GitHub Actions is configured to test and build the image; cloud deployment is not configured. No real OCA data or model performance claims are included.
