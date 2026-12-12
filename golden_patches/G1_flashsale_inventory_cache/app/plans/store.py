from app.errors import StockError
from app.plans.codec import encode
from app.plans.journal import add


def find(db, sku, sheet):
    return db.execute("SELECT * FROM handover_stage WHERE sku=? AND sheet=?", (sku, sheet)).fetchone()


def require(db, sku, sheet):
    plan = find(db, sku, sheet)
    if plan is None:
        raise StockError(404, "Unknown staged handover")
    return plan


def create(db, instruction, station, now, expires):
    row = db.execute("""
        INSERT INTO handover_stage(sku, sheet, proposed_revision, instructions, station, created_at, deadline, state)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'ready') RETURNING *
    """, (instruction["sku"], instruction["sheet"], instruction["expected_revision"], encode(instruction), station, now, expires))
    return row.fetchone()


def set_result(db, plan, state, now, result):
    return db.execute("""
        UPDATE handover_stage SET state=?, classified_at=?, result=?
        WHERE sequence=? AND state='ready' RETURNING *
    """, (state, now, encode(result), plan["sequence"])).fetchone()


def ready(db, sku, count, now=None):
    if now is None:
        return db.execute("""
            SELECT * FROM handover_stage WHERE sku=? AND state='ready' ORDER BY sequence LIMIT ?
        """, (sku, count)).fetchall()
    return db.execute("""
        SELECT * FROM handover_stage WHERE sku=? AND state='ready' AND created_at<=?
        ORDER BY sequence LIMIT ?
    """, (sku, now, count)).fetchall()


def transition(db, row, now, station, event, outcome):
    current = set_result(db, row, event, now, outcome)
    if current is None:
        raise StockError(409, "Stage is already classified")
    add(db, row["sequence"], now, station, event, {"revision": row["proposed_revision"]})
    return current
