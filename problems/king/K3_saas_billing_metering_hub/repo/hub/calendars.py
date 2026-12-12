import json
from calendar_times import preview
from calendar_store import at, latest, save


def command(db, tenant, op, data):
    schedule = data['schedule']
    row = latest(db, tenant, schedule)
    revision = row['revision'] if row else 0
    if op == 'calendar_save':
        revision += 1
        definition = data
        save(db, tenant, schedule, revision, definition)
        status = 201
    elif row is not None:
        if str(data.get('target')) == str(revision):
            row = at(db, tenant, schedule, revision)
        status, definition = 200, json.loads(row['definition'])
    else:
        return 404, {'error':'schedule'}
    return status, {'schedule':schedule,'revision':str(revision),'months':preview(definition,revision)}
