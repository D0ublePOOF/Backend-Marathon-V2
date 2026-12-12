import json
from billing_sql import statement
from calendar_times import preview


CALENDAR = statement('handoff','calendar')
SEAL = statement('handoff','seal')
RECEIPT = statement('handoff','receipt')
RELEASE = statement('handoff','release')


def lookup(db, tenant, manifest):
    row = db.execute(RECEIPT, (tenant,manifest)).fetchone()
    return (row['signature'], json.loads(row['result'])) if row else None


def deadlines(db, tenant, schedule, revision):
    row = db.execute(CALENDAR, (tenant,schedule,revision)).fetchone()
    if row:
        return {item['period']:item['due'] for item in preview(json.loads(row['definition']),revision)}


def certificate(db, tenant, seal, period):
    row = db.execute(SEAL, (tenant,seal,period)).fetchone()
    return json.loads(row['statement']) if row else None


def entries(db, tenant, manifest):
    return [dict(row) for row in db.execute(RELEASE,(tenant,manifest))]
