import json
from . import store


def view(db, tenant, request, record):
    summary = store.read(db, "summary", tenant, request)
    applied = store.read(db, "execution", tenant, request)
    return {"review": request, "sample": record["sample"], "checkpoint": record["checkpoint"],
            "source": record["source"], "destination": record["destination"], "stamp": record["stamp"],
            "environment": record["environment"], "application": record["application"],
            "impact": json.loads(summary["report"]), "repairs": summary["repairs"],
            "applied": json.loads(applied["plan"]) if applied else None}
