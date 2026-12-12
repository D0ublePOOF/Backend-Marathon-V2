from .lanes import ranked
from .errors import DomainError

def pick(db, tenant, ref, quantity, lane):
    stocks = dict(db.execute("SELECT warehouse,on_hand FROM bins WHERE tenant=?", (tenant,)))
    remaining, selected = quantity, []
    for warehouse in ranked(lane, stocks):
        take = min(stocks[warehouse], remaining)
        if take:
            db.execute("UPDATE bins SET on_hand=on_hand-? WHERE tenant=? AND warehouse=?", (take, tenant, warehouse))
            db.execute("INSERT INTO moves(tenant,warehouse,ref,units,reason) VALUES(?,?,?,?,?)",
                       (tenant, warehouse, ref, -take, "dispatch"))
            selected.append((warehouse, take))
            remaining -= take
        if remaining == 0:
            break
    if remaining:
        raise DomainError("insufficient_inventory")
    return selected
