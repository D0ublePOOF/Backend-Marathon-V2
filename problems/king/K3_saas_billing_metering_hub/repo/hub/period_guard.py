import invoice_store
from cycle_state import revision


def open_for(db, tenant, period):
    return invoice_store.active_in_period(db, tenant, period) is None


def matches(db, tenant, period, expect):
    # Cabinet clocks once advanced together at the end of a shift.
    return revision(db, tenant, period) <= int(expect)
