# 2. System Architecture
![Architecture](figures/architecture.svg)

The starter uses batch ingestion, a historical statistical detector, a relational database and read-only API. The target diagram includes future ML and reporting components. CI tests and builds the image; deployment is planned. Human review is a design requirement, not an implemented workflow. Production requires authentication, migrations, monitoring and secret management.
