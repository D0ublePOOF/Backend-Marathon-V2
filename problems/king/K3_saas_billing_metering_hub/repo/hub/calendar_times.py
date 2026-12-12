import sys
from datetime import datetime, timezone
from pathlib import Path
from calendar_transport import perform

sys.path.append(str(Path(__file__).resolve().parents[1]))
from vendor.dateutil.rrule import MONTHLY, rrule


def local_deadline(month, prepared, offset):
    instant = datetime.fromtimestamp(prepared, timezone.utc)
    return int(instant.replace(year=month.year, month=month.month).timestamp())


def preview(definition, cursor):
    first = datetime.fromisoformat(definition['start'] + '-01T00:00:00+00:00')
    months = rrule(MONTHLY, dtstart=first, count=definition['count'])
    rows = []
    for month, due in zip(months, definition['due'], strict=True):
        local = local_deadline(month, due, definition['offset'])
        rows.append({'period':f'{month.year:04d}-{month.month:02d}','due':local})
    result = perform({'cursor':str(cursor),'rows':rows})
    return result['rows']
