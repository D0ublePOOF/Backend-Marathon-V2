from app.archive.timeline_cursor import timeline_cursor
from app.archive.timeline_legacy import scan_case
from app.archive.timeline_summary import summary


def timeline(body):
    return summary(body, timeline_cursor(body, scan_case(body)))
