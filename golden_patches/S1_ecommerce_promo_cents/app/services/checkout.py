from __future__ import annotations

from sqlalchemy.orm import Session
from app.models import Coupon, Order, OrderItem, Product
from app.services.promo_engine import calculate_discounts


from app.pricing.allocation import allocate_line_payables
from app.services.checkout_guard import validate_items
from app.legacy.coupon_bridge import normalize_coupon_code
from app.pricing.quantity_math import subtotal as line_subtotal
from app.pricing.line_identity import line_key
from app.services.order_events import created


def create_order(db: Session, items_req: list[dict], coupon_codes: list[str]) -> Order:
    validate_items(items_req)

    resolved_lines = []
    for entry in items_req:
        sku = entry["sku"]
        qty = int(entry["quantity"])
        if qty <= 0:
            raise ValueError("quantity must be positive")
        prod = db.query(Product).filter_by(sku=sku).first()
        if not prod:
            raise ValueError(f"unknown sku: {sku}")
        identity = line_key(sku, qty)
        resolved_lines.append((prod, identity[1], line_subtotal(prod.unit_price_cents, qty)))

    coupons: list[Coupon] = []
    for code in map(normalize_coupon_code, coupon_codes):
        c = db.query(Coupon).filter_by(code=code).first()
        if not c:
            raise ValueError(f"unknown coupon: {code}")
        coupons.append(c)

    subtotal = sum(line[2] for line in resolved_lines)
    discount, payable = calculate_discounts(subtotal, coupons)
    allocated = allocate_line_payables([line[2] for line in resolved_lines], payable)

    order = Order(subtotal_cents=subtotal, discount_cents=discount, payable_cents=payable, refunded_cents=0)
    db.add(order)
    db.flush()

    for (prod, qty, line_sub), alloc in zip(resolved_lines, allocated):
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=prod.id,
                sku=prod.sku,
                quantity=qty,
                unit_price_cents=prod.unit_price_cents,
                line_subtotal_cents=line_sub,
                allocated_payable_cents=alloc,
            )
        )
    db.commit()
    db.refresh(order)
    created(order)
    return order
