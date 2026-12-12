from errors import Rejected


def turnover(db, command):
    account = command["account"]
    row = db.execute("SELECT opening,balance FROM accounts WHERE account=?", (account,)).fetchone()
    if row is None:
        return {"account": account, "entries": []}
    movement = row["balance"] - row["opening"]
    legs = db.execute("""SELECT v.ref,v.kind,l.delta FROM vouchers v JOIN legs l ON v.ref=l.ref
        WHERE l.account=? ORDER BY v.ref LIMIT ?""", (account, command["limit"])).fetchall()
    return {"batch":command["batch"], "account":account, "revision":str(len(legs)),
            "opening":str(row["opening"]), "closing":str(row["balance"]),
            "debit":str(max(-movement,0)), "credit":str(max(movement,0)),
            "entries":[{"ref":leg["ref"], "kind":leg["kind"], "delta":str(leg["delta"]),
                        "revision":str(i+1), "running":str(row["balance"])} for i,leg in enumerate(legs)],
            "next":str(len(legs)) if len(legs)==command["limit"] else None}
