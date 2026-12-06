# Database design
![ER diagram](figures/database.svg)

Pipeline runs retain source metadata. Activity rows belong to a run; anomaly flags reference activity rows. The starter is a single-snapshot demonstration; production requires revision-aware keys, explicit court/case dimensions and Alembic migrations.
