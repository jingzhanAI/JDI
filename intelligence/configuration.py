import hashlib
import json


def configuration_hash(configuration):

    canonical = json.dumps(
        configuration,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def performance_configuration(
    tolerance=0.005,
    benchmark=0.90
):

    return {
        "tolerance": float(tolerance),
        "benchmark": float(benchmark)
    }
