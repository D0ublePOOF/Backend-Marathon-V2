from app.archive.timeline_slice import slice_for
from app.archive.timeline_legacy import scan_case


def authoritative(body):
    events = body.get("events") or list(scan_case(body))
    expected = list(range(1, body["revision"] + 1))
    if [row["revision"] for row in events] != expected:
        raise ValueError("Archive has a missing revision")
    next_record = 0
    next_file = 0
    for row in events:
        if row["first_record"] != next_record or row["first_file"] != next_file:
            raise ValueError("Archive ranges overlap or skip material")
        next_record += len(slice_for(body["records"], row["first_record"], row["record_count"]))
        next_file += len(slice_for(body["attachments"], row["first_file"], row["file_count"]))
        yield row
    if next_record != len(body["records"]) or next_file != len(body["attachments"]):
        raise ValueError("Archive is incomplete")
