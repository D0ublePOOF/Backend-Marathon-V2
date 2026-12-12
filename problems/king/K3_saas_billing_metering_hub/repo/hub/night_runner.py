from cycle_state import revision
from maintenance import reconcile
from night_lease import active, claim
from night_intake import submit
from night_store import batch, finish_step, mark, steps, view


def run_command(db, operation, data, account):
    tenant, run = data['tenant'], data['run']
    if operation == 'night_submit':
        return submit(db, tenant, data)
    record = batch(db, tenant, run)
    if record is None:
        return 404, {"error": "night_run"}
    if operation == 'night_show':
        return 200, view(db, tenant, run)
    now, owner = data['now'], data['owner']
    if operation == 'night_claim':
        return claim(db, tenant, run, owner, now, data['lease'])
    if not active(record, now, owner, data['fence']):
        return 409, {"error": "night_fence"}
    for item in steps(db, tenant, run):
        if item['state'] == 'pending':
            request = {"tenant": tenant, "period": item['period'], "ticket": item['ticket'],
                       "expect": revision(db, tenant, item['period'])}
            status, answer = reconcile(db, request, account)
            finish_step(db, tenant, run, item['place'], 'done' if status < 300 else 'blocked', answer)
    mark(db, tenant, run, 'done')
    return 200, view(db, tenant, run)
