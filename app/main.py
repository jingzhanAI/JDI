from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.database import SessionLocal
from app.schema_guard import verify_database_revision
from app.models import Activity, Anomaly, PipelineRun
from pipeline.ingest import ingest
from app.routes.intelligence import router as intelligence_router

MAX_FILE_SIZE = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app):
    verify_database_revision()
    yield


app = FastAPI(title="JDI", lifespan=lifespan)

app.include_router(intelligence_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/upload")
def upload_data(
    file: UploadFile = File(...),
    source: str = Form(...)
):
    filename = Path(
        (file.filename or "").replace("\\", "/")
    ).name

    if Path(filename).suffix.lower() not in {
        ".csv", ".tsv", ".xlsx", ".xls"
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "Supported formats: "
                "CSV, TSV, XLSX, XLS."
            )
        )

    source = source.strip()

    if not source or len(source) > 300:
        raise HTTPException(
            status_code=400,
            detail="Provide a valid data source."
        )

    content = file.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 10 MB limit."
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    try:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / filename
            path.write_bytes(content)
            result = ingest(path, source)

        return {
            "status": (
                "duplicate"
                if result == "Already imported"
                else "success"
            ),
            "filename": filename,
            "message": result
        }

    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(
            status_code=400,
            detail=f"Data validation failed: {e}"
        )

    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Database constraint conflict."
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed."
        )


@app.get("/api/overview")
def overview():
    with SessionLocal() as db:
        run = (
            db.query(PipelineRun)
            .order_by(PipelineRun.id.desc())
            .first()
        )

        if not run:
            return {
                "source": "No data imported",
                "records": [],
                "anomalies": []
            }

        records = (
            db.query(Activity)
            .filter_by(run_id=run.id)
            .order_by(Activity.county, Activity.month)
            .all()
        )

        flags = (
            db.query(Anomaly, Activity)
            .join(Activity, Anomaly.activity_id == Activity.id)
            .filter(Activity.run_id == run.id)
            .all()
        )

        return {
            "source": run.source,
            "filename": run.filename,
            "checksum": run.checksum,
            "ingested_at": run.ingested_at,
            "code_version": run.code_version,
            "records": [
                dict(
                    county=r.county,
                    month=r.month,
                    filed=r.filed,
                    disposed=r.disposed
                )
                for r in records
            ],
            "anomalies": [
                dict(
                    county=r.county,
                    month=r.month,
                    score=a.score
                )
                for a, r in flags
            ]
        }


app.mount(
    "/",
    StaticFiles(directory="static", html=True),
    name="frontend"
)
