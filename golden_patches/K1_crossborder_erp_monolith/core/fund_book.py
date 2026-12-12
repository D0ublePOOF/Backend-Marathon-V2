"""Intake and dated statements for the joint claims fund."""
from . import claim_forms
from .errors import DomainError
from .fund_allocation import Position
from .fund_register import Paper, Register, controlled, head, insert


LAST_DAY = 1_000_000


def label(value):
    try:
        return claim_forms.label(value)
    except DomainError:
        raise DomainError("fund_invalid", 422) from None


def integer(value, low=0, high=claim_forms.MAX_SEQUENCE):
    try:
        return claim_forms.sequence(value, low, high)
    except DomainError:
        raise DomainError("fund_invalid", 422) from None


def validate_entry(value, day, internal):
    if not isinstance(value, dict):
        raise DomainError("fund_invalid", 422)
    kind = value.get("kind")
    fields = {"credit": {"kind","amount","until"}, "charge": {"kind","amount"},
              "return": {"kind","amount","charge"}}
    if not isinstance(kind, str) or kind not in fields or value.keys() != fields[kind]:
        raise DomainError("fund_invalid", 422)
    amount = value["amount"]
    limit = 31 if internal and kind == "charge" else 30
    if (not isinstance(amount, str) or not 1 <= len(amount) <= limit
            or not amount.isascii() or not amount.isdecimal() or (len(amount) > 1 and amount[0] == "0")):
        raise DomainError("fund_invalid", 422)
    if kind == "credit":
        integer(value["until"], day, LAST_DAY)
    if kind == "return":
        label(value["charge"])


def statement(db, tenant, fund, through, known=None):
    label(tenant)
    label(fund)
    integer(through, 1, LAST_DAY)
    latest = head(db, tenant, fund)
    cutoff = latest if known is None else integer(known)
    if cutoff > latest:
        raise DomainError("fund_cut")
    register = Register(db, tenant, fund, cutoff)
    return Position(register.business_order(through)).statement(fund, cutoff, through)


def file_note(db, tenant, fund, notice, base, day, entry, replaces=None, internal=False):
    label(tenant)
    label(fund)
    label(notice)
    integer(base)
    integer(day, 1, LAST_DAY)
    if replaces is not None:
        label(replaces)
    validate_entry(entry, day, internal)
    latest = head(db, tenant, fund)
    register = Register(db, tenant, fund, latest)
    if not internal:
        names = {name for name in (notice, replaces) if name is not None}
        names.update(register.roots[name] for name in tuple(names) if name in register.roots)
        if controlled(db, tenant, fund, names):
            raise DomainError("fund_controlled")
    old = register.received.get(notice)
    if old is not None:
        if old.day != day or old.replaces != replaces or old.entry != entry:
            raise DomainError("fund_conflict")
        return {"fund": fund, "notice": notice, "known": old.seq}
    if latest != base:
        raise DomainError("fund_stale")

    paper = Paper(latest + 1, notice, day, replaces, entry)
    register.accept(paper)
    # A correction can invalidate a return whose business day is later than the submitted slip.
    Position(register.business_order(LAST_DAY))
    insert(db, tenant, fund, paper)
    return {"fund": fund, "notice": notice, "known": paper.seq}
