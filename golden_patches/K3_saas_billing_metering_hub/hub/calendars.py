import json
from calendar_times import preview
from calendar_store import at, latest, save


def command(db, tenant, op, data):
    schedule = data['schedule']
    if op == 'calendar_show':
        target = data.get('target')
        row = latest(db, tenant, schedule) if target is None else at(db, tenant, schedule, target)
        if row is None:
            return 404, {'error':'schedule'}
        revision, definition = row['revision'], json.loads(row['definition'])
        return 200, {'schedule':schedule,'revision':str(revision),'months':preview(definition,revision)}
    row = latest(db, tenant, schedule)
    revision = row['revision'] if row else 0
    if revision != int(data['expect']):
        return 409, {'error':'calendar_stale'}
    revision += 1
    fields = ('start','count','offset','day','hour','due')
    definition = {field:data[field] for field in fields}
    months = preview(definition,revision)
    save(db, tenant, schedule, revision, definition)
    return 201, {'schedule':schedule,'revision':str(revision),'months':months}
