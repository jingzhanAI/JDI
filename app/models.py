from sqlalchemy import Column, Integer, String, Float, ForeignKey
from app.database import Base
class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    id = Column(Integer, primary_key=True)
    source = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    checksum = Column(String, unique=True, nullable=False)
    code_version = Column(String, nullable=False)
    ingested_at = Column(String, nullable=False)

    dataset_type = Column(
        String, nullable=True
    )

    schema_id = Column(
        Integer,
        ForeignKey("schema_registry.id", name="fk_pipeline_runs_schema_id"),
        nullable=True
    )
class Activity(Base):
    __tablename__ = "court_activity"
    id = Column(Integer, primary_key=True)
    run_id = Column(Integer, ForeignKey("pipeline_runs.id"), nullable=False)
    county = Column(String, nullable=False)
    month = Column(String, nullable=False)
    filed = Column(Integer, nullable=False)
    disposed = Column(Integer, nullable=False)
class Anomaly(Base):
    __tablename__ = "anomalies"
    id = Column(Integer, primary_key=True)
    activity_id = Column(Integer, ForeignKey("court_activity.id"), nullable=False)
    method = Column(String, nullable=False)
    score = Column(Float, nullable=False)


# ==========================================
# OCA Court Performance Models
# ==========================================

from sqlalchemy import JSON, Date, UniqueConstraint, CheckConstraint


class CourtPerformance(Base):

    __tablename__ = "court_performance"

    __table_args__ = (
        UniqueConstraint("run_id", "source_row"),
    )

    id = Column(Integer, primary_key=True)

    run_id = Column(
        Integer,
        ForeignKey("pipeline_runs.id"),
        nullable=False
    )

    source_row = Column(Integer, nullable=False)
    fiscal_year = Column(Integer, nullable=True)

    ajr = Column(String, nullable=True)
    court_name = Column(String, nullable=True)

    court_creation_date = Column(Date, nullable=True)
    date_judge_assumed_role = Column(Date, nullable=True)

    added = Column(Integer, nullable=True)
    disposed = Column(Integer, nullable=True)
    reactivated = Column(Integer, nullable=True)

    placed_on_inactive_status = Column(
        Integer, nullable=True
    )

    internal_transfers_in = Column(
        Integer, nullable=True
    )

    internal_transferred_out = Column(
        Integer, nullable=True
    )

    total_incoming_cases = Column(
        Integer, nullable=True
    )

    total_outgoing_cases = Column(
        Integer, nullable=True
    )

    clearance_rate = Column(Float, nullable=True)

    raw_record = Column(JSON, nullable=False)


class QualityFlag(Base):

    __tablename__ = "quality_flags"

    id = Column(Integer, primary_key=True)

    performance_id = Column(
        Integer,
        ForeignKey("court_performance.id"),
        nullable=False
    )

    rule = Column(String, nullable=False)
    field = Column(String, nullable=True)
    severity = Column(String, nullable=False)
    message = Column(String, nullable=False)

    observed = Column(String, nullable=True)
    expected = Column(String, nullable=True)

    review_status = Column(
        String,
        nullable=False,
        default="pending"
    )



# ==========================================
# Statistical Intelligence Models
# ==========================================

class ValidationReport(Base):

    __tablename__ = "validation_reports"

    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "report_type",
            "validation_version",
            "configuration_hash",
            name="uq_validation_report_configuration"
        ),
    )

    id = Column(Integer, primary_key=True)

    run_id = Column(
        Integer,
        ForeignKey("pipeline_runs.id"),
        nullable=False,
        index=True
    )

    validation_version = Column(String, nullable=False)
    created_at = Column(String, nullable=False)

    report_type = Column(String, nullable=False)

    configuration_hash = Column(
        String(64),
        nullable=False
    )

    tolerance = Column(Float, nullable=True)
    benchmark = Column(Float, nullable=True)

    total_records = Column(Integer, nullable=False)

    report_json = Column(JSON, nullable=False)


class InvestigationItem(Base):

    __tablename__ = "investigation_items"

    __table_args__ = (
        UniqueConstraint("report_id", "performance_id"),

        UniqueConstraint(
            "report_id", "raw_record_id",
            name="uq_investigation_raw_record"
        ),

        CheckConstraint(
            "(performance_id IS NOT NULL AND raw_record_id IS NULL)"
            " OR "
            "(performance_id IS NULL AND raw_record_id IS NOT NULL)",
            name="ck_investigation_single_target"
        ),
    )

    id = Column(Integer, primary_key=True)

    report_id = Column(
        Integer,
        ForeignKey("validation_reports.id"),
        nullable=False,
        index=True
    )

    performance_id = Column(
        Integer,
        ForeignKey("court_performance.id"),
        nullable=True
    )

    raw_record_id = Column(
        Integer,
        ForeignKey(
            "raw_dataset_records.id",
            name="fk_investigation_raw_record"
        ),
        nullable=True
    )

    priority = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    recommended_action = Column(String, nullable=False)

    evidence = Column(JSON, nullable=False)

    review_status = Column(
        String,
        nullable=False,
        default="pending"
    )

    reviewer = Column(String, nullable=True)
    review_notes = Column(String, nullable=True)
    reviewed_at = Column(String, nullable=True)


# ==========================================
# Multi-Schema Intelligence Models
# ==========================================

from sqlalchemy import CheckConstraint, Boolean
from sqlalchemy.dialects.postgresql import JSONB


JSON_DOCUMENT = JSON().with_variant(
    JSONB(), "postgresql"
)


class SchemaRegistry(Base):

    __tablename__ = "schema_registry"

    __table_args__ = (
        UniqueConstraint(
            "schema_fingerprint",
            "schema_version"
        ),
    )

    id = Column(Integer, primary_key=True)

    dataset_type = Column(
        String, nullable=False, index=True
    )

    schema_version = Column(
        String, nullable=False
    )

    schema_fingerprint = Column(
        String(64), nullable=False
    )

    schema_status = Column(
        String, nullable=False
    )

    target_table = Column(
        String, nullable=False
    )

    column_count = Column(
        Integer, nullable=False
    )

    columns_json = Column(
        JSON_DOCUMENT, nullable=False
    )

    analytics_json = Column(
        JSON_DOCUMENT, nullable=False
    )

    created_at = Column(
        String, nullable=False
    )


class SourceMetadata(Base):

    __tablename__ = "source_metadata"

    id = Column(Integer, primary_key=True)

    run_id = Column(
        Integer,
        ForeignKey("pipeline_runs.id"),
        nullable=False,
        index=True
    )

    source_url = Column(
        String, nullable=False
    )

    page_title = Column(
        String, nullable=True
    )

    fiscal_year = Column(
        Integer, nullable=True
    )

    content_sha256 = Column(
        String(64), nullable=True
    )

    extraction_method = Column(
        String, nullable=False
    )

    extraction_version = Column(
        String, nullable=False
    )

    extracted_at = Column(
        String, nullable=False
    )

    verification_status = Column(
        String,
        nullable=False,
        default="pending_review"
    )

    metadata_json = Column(
        JSON_DOCUMENT, nullable=False
    )


class RawDatasetRecord(Base):

    __tablename__ = "raw_dataset_records"

    __table_args__ = (
        UniqueConstraint("run_id", "source_row"),
    )

    id = Column(Integer, primary_key=True)

    run_id = Column(
        Integer,
        ForeignKey("pipeline_runs.id"),
        nullable=False,
        index=True
    )

    source_row = Column(
        Integer, nullable=False
    )

    raw_record = Column(
        JSON_DOCUMENT, nullable=False
    )


class CourtCaseAging(Base):

    __tablename__ = "court_case_aging"

    __table_args__ = (
        UniqueConstraint(
            "raw_record_id",
            "source_column"
        ),
        CheckConstraint(
            "case_count >= 0",
            name="ck_case_aging_nonnegative"
        ),
    )

    id = Column(Integer, primary_key=True)

    raw_record_id = Column(
        Integer,
        ForeignKey("raw_dataset_records.id"),
        nullable=False,
        index=True
    )

    county_name = Column(
        String, nullable=True, index=True
    )

    court_name = Column(
        String, nullable=True
    )

    case_type = Column(
        String, nullable=False
    )

    case_status = Column(
        String, nullable=False
    )

    age_bucket = Column(
        String, nullable=False
    )

    case_count = Column(
        Integer, nullable=True
    )

    is_total = Column(
        Boolean, nullable=False
    )

    source_column = Column(
        String, nullable=False
    )
