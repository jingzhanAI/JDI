import hashlib
import json


def dataset_checksum(file_checksum, excel_options=None):

    if not excel_options:
        return file_checksum

    selection = {
        "file_checksum": file_checksum,
        "excel_selection": excel_options
    }

    payload = json.dumps(
        selection,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()
