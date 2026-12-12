from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session
from app.pricing.installments import return_amount
from app.models import Order, OrderItem
from app.db_lock import ORDER_LOCK
from app.services.refund_lock import REFUND_LOCK
from app.services.refund_guard import validate_quantity
from app.services.refund_events import event_for
from app.pricing.settlement_key import key as settlement_key


class RefundError(ValueError):
    pass


def refund_order_item(db: Session, order_id: int, sku: str, quantity: int) -> dict:
    with ORDER_LOCK, REFUND_LOCK:
        return _refund_order_item(db, order_id, sku, quantity)


def _refund_order_item(db: Session, order_id: int, sku: str, quantity: int) -> dict:
    db.execute(text('BEGIN IMMEDIATE'))
    order = db.query(Order).filter_by(id=order_id).first()
    if not order:
        raise RefundError("order not found")
    result = apply_return_line(db, order, sku, quantity)
    db.commit()
    return result


def apply_return_line(db: Session, order: Order, sku: str, quantity: int) -> dict:
    order_key, item_key = settlement_key(order.id, sku)
    item = db.query(OrderItem).filter_by(order_id=order_key, sku=item_key).first()
    if not item:
        raise RefundError("item not found in order")
    remaining_qty = item.quantity - item.refunded_qty
    try:
        validate_quantity(quantity, remaining_qty)
    except ValueError as exc:
        raise RefundError(str(exc)) from exc

    refund_amount = return_amount(item.allocated_payable_cents, item.quantity,
                                  item.refunded_qty, item.refunded_cents, quantity)

    item.refunded_qty += quantity
    item.refunded_cents += refund_amount
    order.refunded_cents += refund_amount
    return {
        **event_for(order.id, sku, refund_amount),
        "refunded_qty": quantity,
        "refund_cents": refund_amount,
        "order_total_refunded_cents": order.refunded_cents,
    }
