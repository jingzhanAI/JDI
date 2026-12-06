# 3. Data Source and Provenance

Candidate official sources (availability and export schemas must be verified before integration):
- [Texas Courts Statistics](https://www.txcourts.gov/statistics/)
- [Annual Statistical Reports](https://www.txcourts.gov/statistics/annual-statistical-reports.aspx)
- [Trial Court Activity Database](https://card.txcourts.gov/ReportSelection.aspx)

Initial proposed scope: monthly county-level district court aggregates, 2021–2025, subject to availability. Do not mix court types or reporting definitions. Preserve original exports and document revisions, missing submissions and source-specific field mappings. Do not interpret missing as zero.

![Provenance](figures/provenance.svg)

Canonical CSV: county, month (YYYY-MM), filed, disposed. One row per county-month for a single consistent court/case scope. The starter records source label, file name, SHA-256, UTC ingestion time and code version. Raw file retention and source retrieval timestamps are operator responsibilities in this version. Synthetic sample values are not actual court statistics. Verify redistribution terms before publishing real exports.
