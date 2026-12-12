from datetime import date
import re


class Refusal(Exception):
    def __init__(self, code, status=409):
        self.code = code
        self.status = status


def invalid():
    raise Refusal("trust_packet", 422)


def word(value):
    if not isinstance(value, str) or not value:
        invalid()
    return value


def integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        invalid()
    return value


def decimal(value, digits):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]*", value) or len(value) > digits:
        invalid()
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        invalid()
    try:
        date.fromisoformat(value)
    except ValueError:
        invalid()
    return value


def read_terms(body):
    rows = body.get("lines")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 30:
        invalid()
    terms = []
    invoices = set()
    for row in rows:
        if not isinstance(row, dict):
            invalid()
        invoice = word(row.get("invoice"))
        if invoice in invoices:
            invalid()
        invoices.add(invoice)
        terms.append(dict(invoice=invoice, group=word(row.get("group")), rank=integer(row.get("rank"),31),
                          weight=decimal(row.get("weight"),18)))
    return sorted(terms, key=lambda r: (r["rank"], r["invoice"]))


def read_intent(op, body):
    item = dict(kind=op, ticket=word(body.get("ticket")), day=day(body.get("day")),
                amount=decimal(body.get("amount"),30))
    if op == "post":
        groups = body.get("groups")
        if not isinstance(groups, list) or not groups:
            invalid()
        groups = sorted(word(g) for g in groups)
        if len(set(groups)) != len(groups):
            invalid()
        item["groups"] = groups
    else:
        item["parent"] = word(body.get("parent"))
    return item
