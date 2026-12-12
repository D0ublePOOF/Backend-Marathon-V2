"""Estimate expected damage per warehouse counter row, then total the printed columns."""
from .counter_evidence import bank_credits, charge_on_receipt, current_cut, warehouse_cards
from .errors import DomainError
from .origin_bounds import tight_range
from .origin_trace import visible


def price_row(engine, line, count, purchase, credit):
    gross, = engine.call("claim-line", purchase[0], purchase[1], count)
    covered = min(credit, int(gross))
    return {"line": line["line"], "marked": count, "gross": gross,
            "covered": str(covered), "net": str(int(gross) - covered)}


def quote(db, engine, tenant, claim, form, cut=None):
    latest = current_cut(db, tenant, form)
    when = latest if cut is None else cut
    if any(when[key] > latest[key] for key in latest):
        raise DomainError("recall_cut")
    movements = visible(db, tenant, form["book"], when["origin"], form["through"])
    purchases = warehouse_cards(db, tenant)
    cash = bank_credits(db, tenant, form["statement"])
    lower, upper = [], []
    for line in form["lines"]:
        try:
            units, smallest, largest = tight_range(movements, {tuple(line["lot"])})
        except DomainError as exc:
            raise DomainError("recall_evidence") from exc
        if units != line["units"]:
            raise DomainError("recall_evidence")
        credit = sum(cash.get(entry["voucher"], 0) for entry in form["covers"] if line["line"] in entry["lines"])
        purchase = charge_on_receipt(purchases, line, latest["cost"])
        lower.append(price_row(engine, line, smallest, purchase, credit))
        upper.append(price_row(engine, line, largest, purchase, credit))
    return {"claim": claim, "version": form["version"], "cut": when, "lower": lower, "upper": upper,
            "low": str(sum(int(row["net"]) for row in lower)), "high": str(sum(int(row["net"]) for row in upper))}
