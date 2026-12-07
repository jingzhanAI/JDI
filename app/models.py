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

from sqlalchemy import JSON, Date, UniqueConstraint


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
            "run_id", "validation_version",
            "tolerance", "benchmark"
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

    tolerance = Column(Float, nullable=False)
    benchmark = Column(Float, nullable=False)

    total_records = Column(Integer, nullable=False)

    report_json = Column(JSON, nullable=False)


class InvestigationItem(Base):

    __tablename__ = "investigation_items"

    __table_args__ = (
        UniqueConstraint("report_id", "performance_id"),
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
        nullable=False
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
