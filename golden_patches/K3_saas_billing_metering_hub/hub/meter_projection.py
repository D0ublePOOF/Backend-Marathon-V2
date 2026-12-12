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
    by_period = {period: movement}
    following = db.execute(
        "SELECT period,value FROM meter_reading WHERE tenant=? AND meter=? AND instant>? "
        "ORDER BY instant LIMIT 1", key).fetchone()
    if following:
        # Replacing the starting point of the next interval can move usage across a cutoff.
        previous_start = old if existing else prior
        next_month, stop = following["period"], following["value"]
        after = distance(value, stop)
        before = distance(previous_start, stop)
        by_period[next_month] = by_period.get(next_month, 0) + after - before
    return by_period
