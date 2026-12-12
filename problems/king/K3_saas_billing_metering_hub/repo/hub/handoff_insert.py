from handoff_lookup import deadlines, certificate
from handoff_store import claim, receipt, taken


def create(db, tenant, data):
    manifest, schedule, revision = data['manifest'], data['schedule'], int(data['revision'])
    allowed = deadlines(db,tenant,schedule,revision)
    if allowed is None:
        return 404, {'error':'schedule'}
    for position,item in enumerate(data['items']):
        month, seal = item['period'], item['seal']
        if month not in allowed or certificate(db,tenant,seal,month) is None:
            return 409, {'error':'certificate'}
        if taken(db,tenant,schedule,revision,month):
            continue
        claim(db, [(tenant,manifest,schedule,revision,month,allowed[month],seal,position)])
    return 201, receipt(db,tenant,data)
