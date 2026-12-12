import json

from billing_sql import statement

LATEST = statement('calendar', 'latest')
VERSION = statement('calendar', 'version')
APPEND = statement('calendar', 'append')


def latest(db, tenant, schedule):
    return db.execute(LATEST, (tenant,schedule)).fetchone()


def at(db, tenant, schedule, revision):
    return db.execute(VERSION, (tenant,schedule,revision)).fetchone()


def save(db, tenant, schedule, revision, definition):
    db.execute(APPEND, (tenant,schedule,revision,json.dumps(definition)))
