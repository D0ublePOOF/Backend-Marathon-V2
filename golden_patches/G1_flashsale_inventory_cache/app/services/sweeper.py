from app.clock import event_time
from app.plans.codec import encode
from app.plans.store import transition
from app.services.settlement import settle


def expire(db, body):
    cutoff = event_time(body)
    ids = expire_stock(db, cutoff)
    classify_affected_plans(db, cutoff, ids)
    return {"expired_ids": ids, "expired_count": len(ids)}


def expire_stock(db, cutoff, *, sku=None):
    scope, params = ("", (cutoff,)) if sku is None else (" AND sku=?", (cutoff, sku))
    rows = db.execute(
        "SELECT reservation_id FROM reservations WHERE status='reserved' AND expires_at <= ?"
        + scope + " ORDER BY reservation_id", params,
    ).fetchall()
    ids = [row["reservation_id"] for row in rows]
    for rid in ids:
        settle(db, rid, "expired", sku=sku)
    return ids


def classify_affected_plans(db, cutoff, expired_ids):
    rows = db.execute("""
        WITH recently_expired AS (
            SELECT value AS reservation_id FROM json_each(?)
        ), affected AS (
            SELECT plan.sequence, min(ticket.reservation_id) AS first_expired
            FROM handover_stage plan
            CROSS JOIN json_each(plan.instructions, '$.items') AS item
            JOIN recently_expired ticket
              ON ticket.reservation_id = json_extract(item.value, '$.reservation_id')
            WHERE plan.state = 'ready' AND plan.created_at <= ?
            GROUP BY plan.sequence
        )
        SELECT plan.*, affected.first_expired FROM handover_stage plan
        LEFT JOIN affected ON affected.sequence = plan.sequence
        WHERE plan.state = 'ready' AND plan.created_at <= ?
          AND (plan.deadline <= ? OR affected.first_expired IS NOT NULL)
        ORDER BY plan.sequence
    """, (encode(expired_ids), cutoff, cutoff, cutoff)).fetchall()
    for plan in rows:
        if plan["deadline"] is not None and plan["deadline"] <= cutoff:
            transition(db, plan, cutoff, "sweeper", "expired", None)
            continue
        transition(db, plan, cutoff, "sweeper", "blocked", {
            "detail": "A reservation expired after staging",
            "reservation_id": plan["first_expired"],
        })
