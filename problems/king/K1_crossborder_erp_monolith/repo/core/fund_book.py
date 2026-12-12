"""Cash desk's end-of-day aid statements."""
import json

from .errors import DomainError


def rejected():
    raise DomainError("fund_invalid", 422)


def identifier(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 80 or "\0" in value:
        rejected()
    try:
        value.encode("utf8")
    except UnicodeEncodeError:
        rejected()
    return value


def number(value, low=0, high=9007199254740991):
    if type(value) is not int or not low <= value <= high:
        rejected()
    return value


def head(db, tenant, fund):
    return db.execute("SELECT coalesce(max(seq),0) FROM fund_paper WHERE tenant=? AND fund=?",
                      (tenant, fund)).fetchone()[0]


def paper_entry(day, value, internal):
    if not isinstance(value, dict):
        rejected()
    kind, amount = value.get("kind"), value.get("amount")
    limit = 31 if internal and kind == "charge" else 30
    if (kind not in ("credit", "charge", "return") or not isinstance(amount, str)
            or not amount.isascii() or not amount.isdecimal() or len(amount) > limit):
        rejected()
    if kind == "credit":
        number(value.get("until"), day, 1000000)
    if kind == "return":
        identifier(value.get("charge"))
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def file_note(db, tenant, fund, notice, base, day, entry, replaces=None, internal=False):
    identifier(fund)
    identifier(notice)
    number(base)
    number(day, 1, 1000000)
    encoded = paper_entry(day, entry, internal)
    if replaces is not None:
        identifier(replaces)
    high = head(db, tenant, fund)
    if base != high:
        raise DomainError("fund_stale")
    original = db.execute("SELECT seq,entry FROM fund_paper WHERE tenant=? AND fund=? AND notice=?",
                          (tenant, fund, notice)).fetchone()
    if original:
        if original["entry"] != encoded:
            raise DomainError("fund_conflict")
        return {"fund": fund, "notice": notice, "known": original["seq"]}
    if replaces is not None:
        previous = db.execute("SELECT seq FROM fund_paper WHERE tenant=? AND fund=? AND notice=?",
                              (tenant, fund, replaces)).fetchone()
        if not previous:
            raise DomainError("fund_conflict")
    next_seq = high + 1
    db.execute("INSERT INTO fund_paper(tenant,fund,seq,notice,day,replaces,entry) VALUES(?,?,?,?,?,?,?)",
               (tenant, fund, next_seq, notice, day, replaces, encoded))
    return {"fund": fund, "notice": notice, "known": next_seq}


def charge_line(notice, amount, day, credit_rows):
    draws = []
    due = amount
    for source in credit_rows:
        if source["until"] < day:
            continue
        applied = min(due, source["face"] - source["spent"])
        if applied:
            source["spent"] += applied
            due -= applied
            draws.append({"credit": source["credit"], "amount": applied})
    return {"charge": notice, "face": amount, "returned": 0, "uncovered": due, "allocations": draws}


def return_cash(debit, amount, balances):
    debit["returned"] += amount
    for line in debit["allocations"]:
        paid = min(amount, line["amount"])
        balances[line["credit"]]["spent"] -= paid
        line["amount"] -= paid
        amount -= paid
    debit["uncovered"] = max(0, debit["uncovered"] - amount)


def statement(db, tenant, fund, through, known=None):
    identifier(fund)
    number(through, 1, 1000000)
    latest = head(db, tenant, fund)
    edition = latest if known is None else number(known)
    if edition > latest:
        raise DomainError("fund_cut")
    slips = list(db.execute("SELECT notice,day,replaces,entry FROM fund_paper "
                            "WHERE tenant=? AND fund=? AND seq<=? AND day<=? ORDER BY day,seq",
                            (tenant, fund, edition, through)))
    superseded = {s["replaces"] for s in slips}
    credits, charges = {}, {}
    for slip in slips:
        if slip["notice"] in superseded:
            continue
        name, day = slip["notice"], slip["day"]
        entry = json.loads(slip["entry"])
        amount = int(entry["amount"])
        if entry["kind"] == "credit":
            credits[name] = {"credit": name, "face": amount, "spent": 0, "until": entry["until"]}
        elif entry["kind"] == "charge":
            charges[name] = charge_line(name, amount, day, credits.values())
        elif entry["charge"] in charges:
            return_cash(charges[entry["charge"]], amount, credits)
    cards = []
    for key, credit in credits.items():
        rem = credit["face"] - credit["spent"]
        available = rem if through <= credit["until"] else 0
        cards.append({"credit": key, "face": str(credit["face"]), "spent": str(credit["spent"]),
                      "available": str(available), "expired": str(rem - available)})
    invoices = []
    for key, charge in charges.items():
        parts = [{"credit": a["credit"], "amount": str(a["amount"])} for a in charge["allocations"] if a["amount"]]
        invoices.append({"charge": key, "face": str(charge["face"]), "returned": str(charge["returned"]),
                         "uncovered": str(charge["uncovered"]), "allocations": parts})
    return {"fund": fund, "known": edition, "through": through, "credits": cards, "charges": invoices,
            "available": str(sum(int(a["available"]) for a in cards)),
            "expired": str(sum(int(a["expired"]) for a in cards)),
            "uncovered": str(sum(int(a["uncovered"]) for a in invoices))}
