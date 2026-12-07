import argparse

from app.database import SessionLocal
from app.models import PipelineRun

from metadata.service import collect_metadata
from metadata.persistence import persist_metadata


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("run_id", type=int)

    args = parser.parse_args()

    with SessionLocal() as db:

        run = db.get(PipelineRun, args.run_id)

        if run is None:
            raise ValueError("Pipeline run not found")

        source = run.source

        schema = {
            "dataset_type": (
                run.dataset_type or "unknown"
            )
        }

    metadata = collect_metadata(source, schema)

    if metadata.get("extraction_status") != "success":

        raise RuntimeError(
            "Metadata refresh failed: "
            + str(metadata.get("extraction_error"))
        )

    with SessionLocal.begin() as db:

        record = persist_metadata(
            db,
            args.run_id,
            metadata
        )

        print("Metadata ID:", record.id)
        print("Run ID:", args.run_id)
        print("Dataset name:", metadata.get("dataset_name"))
        print("Year:", metadata.get("source_fiscal_year"))
        print("Provider:", metadata.get("data_provider"))
        print("Content length:", metadata.get("content_length"))

    print("PASS: Metadata refreshed")


if __name__ == "__main__":
    main()
