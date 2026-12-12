import json
import re

from sqlalchemy import text
from app.db_lock import ORDER_LOCK
from app.models import Order, ReturnSlip
from app.services.refund import apply_return_line


class SlipError(ValueError):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


def read_form(packet):
    ticket = packet.get("ticket")
    items = packet.get("items")
    if not isinstance(ticket, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", ticket.strip()):
        raise SlipError(400, "invalid_slip")
    if not isinstance(items, list) or not items:
        raise SlipError(400, "invalid_slip")
    quantities = {}
    for row in items:
        if not isinstance(row, dict):
            raise SlipError(400, "invalid_slip")
        sku, quantity = row.get("sku"), row.get("quantity")
        if not isinstance(sku, str) or not sku or type(quantity) is not int or quantity <= 0:
            raise SlipError(400, "invalid_slip")
        quantities[sku] = quantities.get(sku, 0) + quantity
    return ticket.strip(), quantities


def issue(db, order_id, packet):
    ticket, quantities = read_form(packet)
    with ORDER_LOCK, db.begin():
        db.execute(text("BEGIN IMMEDIATE"))
        order = db.get(Order, order_id)
        if order is None:
            raise SlipError(404, "no_order")
        prior = db.get(ReturnSlip, (order_id, ticket))
        if prior:
            receipt = json.loads(prior.contents)
            if {row["sku"]: row["quantity"] for row in receipt["lines"]} != quantities:
                raise SlipError(409, "ticket_conflict")
            return 200, receipt
        lines = []
        for sku, quantity in quantities.items():
            try:
                credit = apply_return_line(db, order, sku, quantity)
            except ValueError as error:
                raise SlipError(400, "unavailable_line") from error
            lines.append({"sku": sku, "quantity": quantity, "cents": credit["refund_cents"]})
        receipt = {"order_id": order_id, "ticket": ticket, "lines": lines,
                   "refund_cents": sum(row["cents"] for row in lines),
                   "total_refunded_cents": order.refunded_cents}
        db.add(ReturnSlip(order_id=order_id, ticket=ticket, contents=json.dumps(receipt)))
        return 201, receipt
