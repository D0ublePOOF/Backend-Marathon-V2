from app.clock import event_time
from app.services.settlement import settle


def expire(db, body):
    ids = expire_stock(db, event_time(body))
    return {"expired_ids": ids, "expired_count": len(ids)}


def expire_stock(db, cutoff, *, sku=None):
    rows = db.execute("SELECT reservation_id FROM reservations WHERE status='reserved' AND expires_at < ? ORDER BY reservation_id",
                      (cutoff,)).fetchall()
    ids = [row["reservation_id"] for row in rows]
    for rid in ids:
        settle(db, rid, "expired")
    return ids
