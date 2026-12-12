import json

from clearing_routes import by_group, can_route
from trust_journal import calculate, events, source
from trust_statements import boundary
from trust_terms import Refusal, day


def route_agrees(routes, outgoing, debit, incoming, credit):
    return can_route(by_group(outgoing, debit, -1), by_group(incoming, credit, 1), routes)


def check_existing(db, tenant, books):
    # Each changed book can have accepted transfers with several other books.
    # Freeze the original receipts; reconstruct each leg from today's ordered journal.
    placeholders = ",".join("?" for _ in books)
    rows = db.execute(
        f"SELECT from_book,to_book,intent,receipt FROM clearing_moves WHERE tenant=? "
        f"AND (from_book IN ({placeholders}) OR to_book IN ({placeholders}))",
        (tenant, *books, *books))
    journals = {}

    def full(book):
        if book not in journals:
            terms = source(db, tenant, book)
            _, entries = calculate(terms, events(db, tenant, book))
            journals[book] = terms, entries
        return journals[book]

    for row in rows:
        receipt = json.loads(row["receipt"])
        routes = json.loads(row["intent"])["routes"]
        left_terms, left_entries = full(row["from_book"])
        right_terms, right_entries = full(row["to_book"])
        if not route_agrees(routes,
                            left_terms, left_entries[receipt["debit"]["serial"]],
                            right_terms, right_entries[receipt["credit"]["serial"]]):
            raise Refusal("clearing_history")


def trace(db, tenant, receipt, body):
    at = day(body.get("day"))
    result = {"transfer": receipt["transfer"], "day": at}
    for side, name in (("debit", "fromCut"), ("credit", "toCut")):
        leg = receipt[side]
        book = leg["book"]
        history = events(db, tenant, book)
        head = history[-1][0] if history else 0
        cut = boundary(body.get(name, head), head)
        visible = [row for row in history if row[0] <= cut and row[1]["day"] <= at]
        _, entries = calculate(source(db, tenant, book), visible)
        result[name] = cut
        result[side] = entries.get(leg["serial"])
    return result
