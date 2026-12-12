from clearing_desk import checked_trust, command as clearing_command
import posting_store
from timebook import timestamp
from pricing import current_plan
from summary import summary
from receipts import ingest
from invoices import issue, cancel
from meters import record
from maintenance import inspect, reconcile
from replacement import reopen
from night_runner import run_command
from seals import command as statement_command
from calendars import command as calendar_command
from handoff import command as handoff_command
from collection_desk import command as collection_command


def route(db, op, data):
    if op == "reading":
        return record(db, data)
    tenant = data["tenant"]
    account = db.execute("SELECT * FROM account WHERE tenant=?", (tenant,)).fetchone()
    if op == "enroll":
        current_plan(data["plan"])
        if account:
            return 409, {"error": "exists"}
        db.execute("INSERT INTO account VALUES(?,?,0)", (tenant, data["plan"]))
        return 201, {"tenant": tenant}
    if not account:
        return 404, {"error": "tenant"}
    if op.startswith("clearing_"):
        return clearing_command(db, tenant, op, data)
    if op.startswith("trust_"):
        return checked_trust(db, tenant, op, data)
    if op in {"collection_preview","collection_issue","collection_show","collection_statement","collection_post","collection_reverse"}:
        return collection_command(db, tenant, op, data)
    if op == "plan":
        current_plan(data["plan"])
        db.execute("UPDATE account SET plan=? WHERE tenant=?", (data["plan"], tenant))
        return 200, {"plan": data["plan"]}
    if op == "pack":
        db.execute("INSERT INTO pack VALUES(?,?,?,?,0)", (tenant, data["id"], timestamp(data["until"]), int(data["units"])))
        return 201, {"id": data["id"]}
    if op == "usage":
        return ingest(db, data, account)
    if op.startswith("night_") and op in {"night_submit", "night_show", "night_claim", "night_tick"}:
        return run_command(db, op, data, account)
    if op in {"seal_fetch", "seal_post"}:
        return statement_command(db, tenant, op, data)
    if op in {"calendar_show", "calendar_save"}:
        return calendar_command(db, tenant, op, data)
    if op in {"handoff_import", "handoff_export"}:
        return handoff_command(db, tenant, op, data)
    if op == "review":
        return 200, inspect(db, tenant, data["period"])
    if op == "reconcile":
        return reconcile(db, data, account)
    if op == "reopen":
        return reopen(db, data, account)
    if op == "quote":
        return 200, summary(db, tenant, data["period"])
    if op == "generation":
        return 200, {"generation": account["generation"]}
    if op == "issue":
        return issue(db, data)
    if op == "void":
        return cancel(db, data, account["plan"])
    if op == "book":
        return 200, posting_store.book(db, tenant)
    return 404, {"error": "operation"}
