import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "sql" / "impact"
COMMANDS = {path.stem: path.read_text(encoding="utf-8") for path in ROOT.glob("*.sql")}


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def query(db, action, **params):
    return db.execute(COMMANDS[action], params)


def read(db, operation, tenant, request):
    return query(db, operation, tenant=tenant, request=request).fetchone()


def project(db, tenant, request, summary, repairs):
    query(db, "project", tenant=tenant, request=request, report=wire(summary), repairs=repairs)
