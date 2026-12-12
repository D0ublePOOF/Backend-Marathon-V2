from app.archive.timeline import timeline
from app.archive.dispatch_report import dispatch_report
from app.archive.desktop_view import desktop_view
from app.archive.mailroom import manifest
from app.archive.rollup import decision_rollup
from app.filing.profile import filing_profile
from app.filing.sections import sectioned


def material(body):
    ticket = body["ticket"]
    packet = {
        "serial": body["serial"],
        "edition": body["edition"],
        "timeline": timeline(body["archive"]),
        "dispatch": dispatch_report(body["dispatches"]),
        "desk": desktop_view(ticket),
        "mail": manifest(ticket),
        "ballots": decision_rollup(ticket),
        "form": ticket["form_data"],
    }
    return sectioned(packet, filing_profile())
