from night_store import batch, new, view


def submit(db, tenant, data):
    run = data['run']
    if batch(db, tenant, run):
        return 200, view(db, tenant, run)
    new(db, tenant, run, data['steps'])
    return 201, view(db, tenant, run)
