from app.archive.desktop_view import desktop_view
from app.archive.mailroom import manifest
from app.archive.rollup import decision_rollup

EXPORTS = {"desk": desktop_view, "mail": manifest, "ballots": decision_rollup}


def render(body):
    formatter = EXPORTS.get(body["format"])
    if formatter is None:
        raise LookupError("Unknown report")
    return formatter(body["ticket"])
