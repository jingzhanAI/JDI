from collections import defaultdict

from app.models import Activity, Anomaly

from ml.detection import historical_z


def persist_monthly_activity(db, run_id, rows):

    from pipeline.ingest import validate

    records = validate(rows)

    histories = defaultdict(list)

    anomaly_count = 0

    for record in records:

        county = record["county"]

        activity = Activity(
            run_id=run_id,
            county=county,
            month=record["month"],
            filed=record["filed"],
            disposed=record["disposed"]
        )

        db.add(activity)
        db.flush()

        history = histories[county]

        score = historical_z(
            record["filed"],
            history[-12:]
        )

        if score is not None and abs(score) > 3:

            db.add(
                Anomaly(
                    activity_id=activity.id,
                    method="historical_z",
                    score=float(score)
                )
            )

            anomaly_count += 1

        history.append(record["filed"])

    db.flush()

    return {
        "typed_records": len(records),
        "anomaly_count": anomaly_count
    }
