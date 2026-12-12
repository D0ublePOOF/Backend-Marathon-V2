from app.archive.timeline_row import timeline_row
from app.archive.timeline_slice import slice_for


def timeline_cursor(body, events):
    for row in events:
        ballots = slice_for(body["records"], row["first_record"], row["record_count"])
        files = slice_for(body["attachments"], row["first_file"], row["file_count"])
        yield timeline_row(row, ballots, files)
