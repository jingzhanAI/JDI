# 4. Repository Structure

| Path | Responsibility |
|---|---|
| app/main.py | FastAPI read-only endpoints |
| app/database.py | SQLAlchemy connection and sessions |
| app/models.py | PostgreSQL table definitions |
| pipeline/ingest.py | CSV validation, provenance and transactional load |
| ml/detection.py | Historical Z-score detection |
| static/ | HTML, CSS and JavaScript dashboard |
| data/sample/ | Synthetic demo data |
| tests/ | Unit tests |
| docs/figures/ | Editable Graphviz source, SVG and PNG figures |
| Dockerfile | Application image |
| docker-compose.yml | Local app and PostgreSQL |
| .github/workflows/ci.yml | Test and build automation |
