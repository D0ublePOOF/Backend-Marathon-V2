import json
import os
import sqlite3
import sys
from commands import route
from db import connect
from money_wire import emit
from pricing import REGISTER

READ = {"clearing_copy", "clearing_trace", "trust_view", "trust_copy", "trust_bridge", "collection_preview", "collection_show", "collection_statement", "quote", "book", "generation", "review", "night_show", "seal_fetch", "calendar_show", "handoff_export"}


def call(db, op, data):
    db.execute("BEGIN" if op in READ else "BEGIN IMMEDIATE")
    try:
        status, result = route(db, op, data)
        if status < 300 and not op.startswith(("collection_", "trust_", "clearing_")) and op not in READ and (op != "reading" or status == 201):
            db.execute("UPDATE account SET generation=generation+1 WHERE tenant=?", (data["tenant"],))
        row = db.execute("SELECT generation FROM account WHERE tenant=?", (data["tenant"],)).fetchone()
        db.commit()
        return [status, result, row[0] if row else -1]
    except BaseException:
        db.rollback()
        raise


if __name__ == "__main__":
    db = connect(os.environ["BILLING_DB"])
    try:
        for line in sys.stdin:
            sequence = None
            try:
                packet = json.loads(line)
                sequence = packet["sequence"]
                reply = call(db, packet["op"], packet["data"])
            except (KeyError, TypeError, ValueError, sqlite3.IntegrityError):
                reply = [422, {"error": "packet"}, -1]
            except Exception as error:
                print(error, file=sys.stderr, flush=True)
                reply = [503, {"error": "dependency"}, -1]
            frame = {"sequence": sequence, "reply": [reply[0], emit(reply[1]), reply[2]]}
            print(json.dumps(frame, ensure_ascii=True), flush=True)
    finally:
        REGISTER.close()
        db.close()
