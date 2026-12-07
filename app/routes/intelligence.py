from fastapi import APIRouter, HTTPException, Query

from app.database import SessionLocal

from app.models import (
    PipelineRun,
    ValidationReport,
    InvestigationItem
)


router = APIRouter(
    prefix="/api/intelligence",
    tags=["Intelligence"]
)


@router.get("/runs")
def list_runs():

    with SessionLocal() as db:

        rows = (
            db.query(ValidationReport, PipelineRun)
            .join(
                PipelineRun,
                ValidationReport.run_id == PipelineRun.id
            )
            .order_by(ValidationReport.id.desc())
            .all()
        )

        return [
            {
                "report_id": report.id,
                "run_id": run.id,
                "filename": run.filename,
                "source": run.source,
                "checksum": run.checksum,
                "created_at": report.created_at,
                "total_records": report.total_records,
                "validation_version":
                    report.validation_version
            }
            for report, run in rows
        ]


@router.get("/latest")
def latest_report():

    with SessionLocal() as db:

        report = (
            db.query(ValidationReport)
            .order_by(ValidationReport.id.desc())
            .first()
        )

        if report is None:
            raise HTTPException(
                status_code=404,
                detail="No validation reports available."
            )

        return {
            "report_id": report.id,
            "run_id": report.run_id,
            "created_at": report.created_at,
            "report": report.report_json
        }


@router.get("/reports/{report_id}")
def get_report(report_id: int):

    with SessionLocal() as db:

        report = db.get(
            ValidationReport,
            report_id
        )

        if report is None:
            raise HTTPException(
                status_code=404,
                detail="Report not found."
            )

        return {
            "report_id": report.id,
            "run_id": report.run_id,
            "created_at": report.created_at,
            "report": report.report_json
        }


@router.get("/reports/{report_id}/investigations")
def get_investigations(
    report_id: int,
    priority: str | None = None,
    review_status: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):

    with SessionLocal() as db:

        if db.get(ValidationReport, report_id) is None:
            raise HTTPException(
                status_code=404,
                detail="Report not found."
            )

        query = (
            db.query(InvestigationItem)
            .filter_by(report_id=report_id)
        )

        if priority:
            query = query.filter_by(
                priority=priority
            )

        if review_status:
            query = query.filter_by(
                review_status=review_status
            )

        total = query.count()

        items = (
            query
            .order_by(InvestigationItem.id)
            .offset(offset)
            .limit(limit)
            .all()
        )

        return {
            "report_id": report_id,
            "total": total,
            "offset": offset,
            "limit": limit,
            "items": [
                {
                    "id": item.id,
                    "performance_id": item.performance_id,
                    "priority": item.priority,
                    "reason": item.reason,
                    "recommended_action":
                        item.recommended_action,
                    "review_status": item.review_status,
                    "evidence": item.evidence
                }
                for item in items
            ]
        }
