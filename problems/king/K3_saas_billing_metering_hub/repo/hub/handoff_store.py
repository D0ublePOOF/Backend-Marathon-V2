import json

from billing_sql import statement
from handoff_lookup import entries
from handoff_sign import canonical

FIND_CLAIM = statement('handoff', 'find_claim')
CLAIM = statement('handoff', 'claim')
RECORD = statement('handoff', 'record_manifest')


def taken(db, tenant, schedule, revision, month):
    return db.execute(FIND_CLAIM, (tenant,schedule,revision,month)).fetchone() is not None


def claim(db, claims):
    db.executemany(CLAIM, claims)


def receipt(db, tenant, data):
    manifest, schedule, revision = data['manifest'], data['schedule'], data['revision']
    body = {'manifest':manifest,'schedule':schedule,'revision':revision,'items':entries(db,tenant,manifest)}
    db.execute(RECORD,(tenant,manifest,canonical(data),json.dumps(body,ensure_ascii=False)))
    return body
