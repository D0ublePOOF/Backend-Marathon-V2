from night_store import batch, new, steps, view


def signature(items):
    return [(item['period'], item['ticket'], int(item['expect'])) for item in items]


def submit(db, tenant, data):
    run = data['run']
    if batch(db, tenant, run):
        if signature(steps(db, tenant, run)) != signature(data['steps']):
            return 409, {"error": "night_conflict"}
        return 200, view(db, tenant, run)
    new(db, tenant, run, data['steps'])
    return 201, view(db, tenant, run)
