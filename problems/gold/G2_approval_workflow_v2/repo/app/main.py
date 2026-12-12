import json
import sys

from app.assets import preset
from app.editions.report import edition_diff
from app.filing.dossier import dossier
from app.filing.excerpt import excerpt
from app.filing.excerpt_errors import ExcerptError
from app.archive.dispatch_report import dispatch_report
from app.archive.timeline import timeline
from app.compat.dispatch import from_desk
from app.reports import render
from app.services.dispatch import prepare_dispatch
from app.services.template_registry import compile_template
from app.services.workflow_engine import validate_form


def handle(kind, body):
    if kind == "dispatch":
        return prepare_dispatch(body)
    if kind == "desk_dispatch":
        return prepare_dispatch(from_desk(body))
    if kind == "edition_diff":
        return edition_diff(body)
    if kind == "excerpt":
        return excerpt(body)
    if kind == "dossier":
        return dossier(body)
    if kind == "timeline":
        return timeline(body)
    if kind == "dispatch_report":
        return dispatch_report(body)
    if kind == "publish":
        return compile_template(body)
    if kind == "form":
        return validate_form(body["required_fields"], body["form_data"])
    if kind == "report":
        return render(body)
    if kind == "card":
        return preset(body["name"])
    raise LookupError("Unknown service")


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        try:
            request = json.loads(line)
            value = handle(request["kind"], request["body"])
            reply = {"status": 200, "value": value}
        except ExcerptError as exc:
            reply = {"status": exc.status, "value": str(exc)}
        except LookupError as exc:
            reply = {"status": 404 if type(exc) is LookupError else 400, "value": str(exc)}
        except (TypeError, ValueError, AttributeError) as exc:
            reply = {"status": 400, "value": str(exc)}
        print(json.dumps(reply, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
