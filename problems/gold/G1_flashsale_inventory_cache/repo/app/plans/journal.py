from app.plans.codec import encode


def add(db, plan, now, station, event, detail=None):
    db.execute("""
        INSERT INTO handover_event(plan, occurred_at, station, event, detail)
        VALUES (?, ?, ?, ?, ?)
    """, (plan, now, station, event, encode(detail) if detail is not None else None))
