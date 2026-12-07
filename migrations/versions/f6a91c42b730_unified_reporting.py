"""Unified multi-schema reporting.

Revision ID: f6a91c42b730
Revises: d5fc467db02a
"""

from alembic import op
import sqlalchemy as sa
import hashlib
import json


revision = "f6a91c42b730"
down_revision = "d5fc467db02a"
branch_labels = None
depends_on = None


OLD_UNIQUE = (
    "validation_reports_run_id_"
    "validation_version_tolerance_benc_key"
)


def upgrade():

    op.add_column(
        "validation_reports",
        sa.Column(
            "report_type",
            sa.String(),
            nullable=True
        )
    )

    op.add_column(
        "validation_reports",
        sa.Column(
            "configuration_hash",
            sa.String(64),
            nullable=True
        )
    )

    connection = op.get_bind()

    reports = connection.execute(
        sa.text("""
            SELECT id, tolerance, benchmark
            FROM validation_reports
        """)
    ).mappings().all()

    for report in reports:

        configuration = {
            "tolerance": float(report["tolerance"]),
            "benchmark": float(report["benchmark"])
        }

        canonical = json.dumps(
            configuration,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False
        )

        digest = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

        connection.execute(
            sa.text("""
                UPDATE validation_reports
                SET report_type = :report_type,
                    configuration_hash = :digest
                WHERE id = :id
            """),
            {
                "report_type": "court_performance",
                "digest": digest,
                "id": report["id"]
            }
        )

    for column in [
        "report_type",
        "configuration_hash"
    ]:
        op.alter_column(
            "validation_reports",
            column,
            nullable=False
        )

    op.drop_constraint(
        OLD_UNIQUE,
        "validation_reports",
        type_="unique"
    )

    op.alter_column(
        "validation_reports",
        "tolerance",
        nullable=True
    )

    op.alter_column(
        "validation_reports",
        "benchmark",
        nullable=True
    )

    op.create_unique_constraint(
        "uq_validation_report_configuration",
        "validation_reports",
        [
            "run_id",
            "report_type",
            "validation_version",
            "configuration_hash"
        ]
    )

    op.add_column(
        "investigation_items",
        sa.Column(
            "raw_record_id",
            sa.Integer(),
            nullable=True
        )
    )

    op.alter_column(
        "investigation_items",
        "performance_id",
        nullable=True
    )

    op.create_foreign_key(
        "fk_investigation_raw_record",
        "investigation_items",
        "raw_dataset_records",
        ["raw_record_id"],
        ["id"]
    )

    op.create_unique_constraint(
        "uq_investigation_raw_record",
        "investigation_items",
        ["report_id", "raw_record_id"]
    )

    op.create_check_constraint(
        "ck_investigation_single_target",
        "investigation_items",
        """
        (performance_id IS NOT NULL
         AND raw_record_id IS NULL)
        OR
        (performance_id IS NULL
         AND raw_record_id IS NOT NULL)
        """
    )


def downgrade():

    connection = op.get_bind()

    incompatible_reports = connection.execute(
        sa.text("""
            SELECT COUNT(*)
            FROM validation_reports
            WHERE report_type <> 'court_performance'
               OR tolerance IS NULL
               OR benchmark IS NULL
        """)
    ).scalar_one()

    incompatible_items = connection.execute(
        sa.text("""
            SELECT COUNT(*)
            FROM investigation_items
            WHERE raw_record_id IS NOT NULL
               OR performance_id IS NULL
        """)
    ).scalar_one()

    if incompatible_reports or incompatible_items:
        raise RuntimeError(
            "Downgrade blocked: multi-schema data "
            "cannot be represented by the old schema."
        )

    op.drop_constraint(
        "ck_investigation_single_target",
        "investigation_items",
        type_="check"
    )

    op.drop_constraint(
        "uq_investigation_raw_record",
        "investigation_items",
        type_="unique"
    )

    op.drop_constraint(
        "fk_investigation_raw_record",
        "investigation_items",
        type_="foreignkey"
    )

    op.alter_column(
        "investigation_items",
        "performance_id",
        nullable=False
    )

    op.drop_column(
        "investigation_items",
        "raw_record_id"
    )

    op.drop_constraint(
        "uq_validation_report_configuration",
        "validation_reports",
        type_="unique"
    )

    op.alter_column(
        "validation_reports",
        "tolerance",
        nullable=False
    )

    op.alter_column(
        "validation_reports",
        "benchmark",
        nullable=False
    )

    op.create_unique_constraint(
        OLD_UNIQUE,
        "validation_reports",
        [
            "run_id",
            "validation_version",
            "tolerance",
            "benchmark"
        ]
    )

    op.drop_column(
        "validation_reports",
        "configuration_hash"
    )

    op.drop_column(
        "validation_reports",
        "report_type"
    )
