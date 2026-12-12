from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session
from app.pricing.installments import return_amount
from app.models import Order, OrderItem


class RefundError(ValueError):
    pass


def refund_order_item(db: Session, order_id: int, sku: str, quantity: int) -> dict:
    db.execute(text('BEGIN IMMEDIATE'))
    order = db.query(Order).filter_by(id=order_id).first()
    if not order:
        raise RefundError("order not found")
    item = db.query(OrderItem).filter_by(order_id=order_id, sku=sku).first()
    if not item:
        raise RefundError("item not found in order")
    remaining_qty = item.quantity - item.refunded_qty
    if quantity <= 0 or quantity > remaining_qty:
        raise RefundError("invalid refund quantity")
    refund_amount = return_amount(item.allocated_payable_cents, item.quantity,
                                  item.refunded_qty, item.refunded_cents, quantity)
    item.refunded_qty += quantity
    item.refunded_cents += refund_amount
    order.refunded_cents += refund_amount
    db.commit()
    return {"order_id": order.id, "sku": sku, "refunded_qty": quantity,
            "refund_cents": refund_amount, "order_total_refunded_cents": order.refunded_cents}
