import re
from decimal import Decimal, InvalidOperation
from .errors import DomainError

def whole(value, minimum=1):
    if type(value) is not int or not minimum <= value <= 1_000_000:
        raise DomainError("bad_quantity", 422)
    return value

def amount(value, *, fractional=False):
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise DomainError("bad_amount", 422)
    if not number.is_finite() or number < 0 or number > 10**16:
        raise DomainError("bad_amount", 422)
    if fractional and number.as_tuple().exponent < -8:
        raise DomainError("unsupported_precision", 422)
    if not fractional and number != number.to_integral_value():
        raise DomainError("minor_units_required", 422)
    return "0" if number.is_zero() else format(number.normalize(), "f")

def payout_terms(body):
    if "payout" not in body:
        return None
    terms = body["payout"]
    if not isinstance(terms, dict) or set(terms) != {"currency", "rate"}:
        raise DomainError("invalid_payout", 422)
    currency, rate = terms["currency"], terms["rate"]
    if (not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency)
            or not isinstance(rate, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,11})(\.[0-9]{1,12})?", rate)
            or Decimal(rate) <= 0):
        raise DomainError("invalid_payout", 422)
    normalized = rate.rstrip("0").rstrip(".") if "." in rate else rate
    return {"currency": currency, "rate": normalized}


def record_payout(db, engine, tenant, doc, local_credit, terms):
    currency, rate = terms["currency"], terms["rate"]
    prior = db.execute("SELECT exact_total,paid FROM refund_payout WHERE tenant=? AND doc=? AND currency=?",
                       (tenant, doc, currency)).fetchone()
    exact, paid = prior or ("0", "0")
    exact, delta, paid = engine.call("refund-payout", exact, paid, local_credit, rate)
    db.execute("INSERT INTO refund_payout VALUES(?,?,?,?,?) ON CONFLICT(tenant,doc,currency) DO UPDATE "
               "SET exact_total=excluded.exact_total,paid=excluded.paid", (tenant, doc, currency, exact, paid))
    return {**terms, "minor": delta, "paid": paid}
