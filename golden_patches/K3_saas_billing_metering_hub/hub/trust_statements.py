from trust_journal import calculate
from trust_terms import Refusal, day, integer, invalid


def boundary(value, head):
    cut = integer(value, 2**53 - 1)
    if cut > head:
        raise Refusal("trust_cut")
    return cut


def balances(terms, history, cutoff_day, cut):
    visible = [(serial, item) for serial, item in history if serial <= cut and item["day"] <= cutoff_day]
    due, _ = calculate(terms, visible)
    return {r["invoice"]: int(r["original"]) - due[r["invoice"]] for r in terms}


def view(book, terms, history, body):
    head = history[-1][0] if history else 0
    at = day(body.get("day"))
    cut = boundary(body.get("cut", head), head)
    values = balances(terms, history, at, cut)
    lines = []
    for row in terms:
        key = row["invoice"]
        lines.append(dict(invoice=key, paid=str(values[key]), due=str(int(row["original"])-values[key])))
    return dict(book=book, day=at, cut=cut, lines=lines, paid=str(sum(values.values())),
                due=str(sum(int(r["due"]) for r in lines)))


def bridge(book, terms, history, body):
    head = history[-1][0] if history else 0
    start, end = day(body.get("start")), day(body.get("end"))
    old, new = boundary(body.get("oldCut"),head), boundary(body.get("newCut"),head)
    if end < start or old > new:
        invalid()
    opening = balances(terms, history, start, old)
    next_day = balances(terms, history, end, old)
    late_day = balances(terms, history, start, new)
    closing = balances(terms, history, end, new)
    lines = []
    for row in terms:
        id = row["invoice"]
        base = opening[id]
        business = next_day[id] - base
        late = late_day[id] - base
        lines.append(dict(invoice=id, opening=str(base), business=str(business), late=str(late),
                          overlap=str(closing[id]-base-business-late), closing=str(closing[id])))
    return dict(book=book, lines=lines)
