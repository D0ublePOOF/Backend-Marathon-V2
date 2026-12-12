from app.filing.posting_check import ordered_posting


def matching_revision(timeline, dispatch):
    if timeline["revision"] != dispatch["revision"]:
        raise ValueError("Archive components represent different revisions")
    if ordered_posting(timeline["events"]) != dispatch["dispatches"]:
        raise ValueError("Archive has a split dispatch sequence")
