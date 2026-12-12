"""Prepare the recall reserve and its two printed schedules."""
from itertools import chain

from .claim_sources import current_cut, paid_faces, purchase_terms
from .claim_witnesses import feasible_vectors
from .errors import DomainError
from .origin_trace import visible


def schedule(lines, entries):
    rows = []
    for line, entry in zip(lines, entries, strict=True):
        marked, gross, covered, net = entry.split(",")
        rows.append({"line": line["line"], "marked": int(marked), "gross": gross,
                     "covered": covered, "net": net})
    return rows


def quote(db, engine, tenant, claim, form, cut=None):
    head = current_cut(db, tenant, form)
    if cut is None:
        cut = head
    elif any(cut[name] > latest for name, latest in head.items()):
        raise DomainError("recall_cut")

    lines = form["lines"]
    events = visible(db, tenant, form["book"], cut["origin"], form["through"])
    prices = purchase_terms(db, tenant, cut["cost"], lines)
    faces = paid_faces(db, tenant, form["statement"], cut["bank"])
    index = {line["line"]: i for i, line in enumerate(lines)}
    covers = [(faces.get(cover["voucher"], 0), *(index[name] for name in cover["lines"]))
              for cover in form["covers"]]
    vectors = feasible_vectors(events, lines)
    fields = (",".join(map(str, row)) for row in chain(prices, covers, vectors))
    low, high, *entries = engine.call("claim-reserve", len(lines), len(covers), *fields)
    return {"claim": claim, "version": form["version"], "cut": cut, "low": low, "high": high,
            "lower": schedule(lines, entries[:len(lines)]), "upper": schedule(lines, entries[len(lines):])}
