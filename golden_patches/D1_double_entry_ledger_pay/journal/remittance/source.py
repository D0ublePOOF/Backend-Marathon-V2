from errors import Rejected
from .store import load_document


def material(db, source, merchant):
    if "tape" in source:
        tape = load_document(db, "tape", source["tape"])
        if tape["merchant"] != merchant:
            raise Rejected("LINEAGE")
        return tape["revision"], related(tape["events"], merchant)
    return from_frozen_book(db, source["batch"], merchant)


def from_frozen_book(db, batch, merchant):
    job = db.execute("SELECT revision,state FROM closing_job WHERE batch=?", (batch,)).fetchone()
    if job is None:
        raise Rejected("MISSING")
    if job["state"] != "published":
        raise Rejected(job["state"].upper())
    exists = db.execute("SELECT 1 FROM closing_line WHERE batch=? AND account=?",
                        (batch, merchant)).fetchone()
    if exists is None:
        raise Rejected("MISSING")
    rows = db.execute(
        "SELECT s.revision,v.ref,v.kind,v.payer,v.payee,v.amount,v.origin "
        "FROM vouchers v JOIN journal_voucher_stamp s ON s.ref=v.ref "
        "WHERE s.revision<=? ORDER BY s.revision", (job["revision"],)
    )
    events = [{
        "rev": str(row["revision"]), "ref": row["ref"], "kind": row["kind"],
        "from": row["payer"] if row["kind"] == "P" else row["payee"],
        "to": row["payee"] if row["kind"] == "P" else row["payer"],
        "principal": str(row["amount"]),
        "origin": row["origin"],
    } for row in rows]
    return str(job["revision"]), related(events, merchant)


def related(events, merchant):
    originals = {event["ref"] for event in events if event["kind"] == "P" and event["to"] == merchant}
    return [event for event in events if event["to"] == merchant or event["origin"] in originals]


def check_prefix(parent, revision, history):
    anchor = int(parent["summary"]["revision"])
    if int(revision) < anchor:
        raise Rejected("LINEAGE")
    prefix = [event for event in history if int(event["rev"]) <= anchor]
    if prefix != parent["history"]:
        raise Rejected("HISTORY")
