"""Project the month's meter movement from a desk reading."""
def distance(before, after):
    if before is None or after is None:
        return 0
    return (after - before) % 10_000


def adjustments(db, tenant, meter, instant, period, value):
    key = tenant, meter, instant
    left = db.execute(
        "SELECT value FROM meter_reading WHERE tenant=? AND meter=? AND instant<? "
        "ORDER BY instant DESC LIMIT 1", key).fetchone()
    existing = db.execute(
        "SELECT value FROM meter_reading WHERE tenant=? AND meter=? AND instant=?", key).fetchone()
    prior = left["value"] if left else None
    old = existing["value"] if existing else None
    movement = distance(prior, value) - distance(prior, old)
    return {period: movement}
