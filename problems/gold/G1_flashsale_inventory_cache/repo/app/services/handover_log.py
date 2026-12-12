import json


def lookup(db, sku, sheet, instructions=None):
    del instructions
    return db.execute(
        "SELECT instructions, confirmation FROM handover_log WHERE sku=? AND sheet=?",
        (sku, sheet),
    ).fetchone()


def record(db, sku, sheet, instructions, confirmation):
    db.execute(
        "INSERT INTO handover_log(sku,sheet,instructions,confirmation) VALUES(?,?,?,?)",
        (sku, sheet, json.dumps(instructions), json.dumps(confirmation)),
    )
