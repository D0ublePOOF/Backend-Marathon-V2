"""Counter worksheet retained from the pilot when a merchant had only one till."""
from errors import Rejected

def balance_sheet(db, plan, req):
    account = db.execute("SELECT balance FROM accounts WHERE account=?", (plan["merchant"],)).fetchone()
    if account is None:
        raise Rejected("MISSING")
    remaining = int(account[0])
    items = []
    for bill in plan["bills"]:
        face = int(bill["face"])
        draw = min(face, remaining)
        remaining -= draw
        items.append({"id":bill["id"],"face":str(face),"paid":str(draw),"open":str(face-draw)})
    invoices = sum(int(item["paid"]) for item in items)
    return {"roll":req["roll"],"merchant":plan["merchant"],"plan":plan["plan"],
            "revision":"0","parent":None,"bills":items,"receipts":0,"held":0,
            "applied":str(invoices),"excess":str(remaining)}
