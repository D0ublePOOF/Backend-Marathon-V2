from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from app.db import init_engine
from app.legacy.counter import router as counter
from app.reports.route import router as reports
from app.models import Coupon, Order, Product
from app.services.checkout import create_order
from app.services.promo_engine import PromoValidationError
from app.services.refund import RefundError, refund_order_item
from app.compat.currency_wire import cents
from app.compat.order_wire import order_id
from app.pricing.audit_fields import totals
from app.reports.line_view import line


class ProductReq(BaseModel):
    sku: str
    name: str
    unit_price_cents: int


class CouponReq(BaseModel):
    code: str
    coupon_type: str
    percent_off: int = 0
    amount_off_yuan: str = "0"
    min_spend_yuan: str = "0"


class CheckoutReq(BaseModel):
    items: list[dict]
    coupons: list[str] = []


class RefundReq(BaseModel):
    sku: str
    quantity: int


def create_app(db_url: str = "sqlite:///:memory:") -> FastAPI:
    app = FastAPI(title="Legacy Ecommerce Promo Engine")
    _, SessionLocal = init_engine(db_url)
    app.state.SessionLocal = SessionLocal
    app.include_router(counter)
    app.include_router(reports)

    @app.post("/api/products", status_code=201)
    def add_product(req: ProductReq, request: Request):
        with request.app.state.SessionLocal() as db:
            p = Product(sku=req.sku, name=req.name, unit_price_cents=req.unit_price_cents)
            db.add(p)
            db.commit()
            return {"id": p.id, "sku": p.sku, "unit_price_cents": p.unit_price_cents}

    @app.post("/api/coupons", status_code=201)
    def add_coupon(req: CouponReq, request: Request):
        with request.app.state.SessionLocal() as db:
            c = Coupon(
                code=req.code,
                coupon_type=req.coupon_type,
                percent_off=req.percent_off,
                amount_off_yuan=req.amount_off_yuan,
                min_spend_yuan=req.min_spend_yuan,
            )
            db.add(c)
            db.commit()
            return {"id": c.id, "code": c.code}

    @app.post("/api/orders/checkout", status_code=201)
    def checkout(req: CheckoutReq, request: Request):
        with request.app.state.SessionLocal() as db:
            try:
                order = create_order(db, req.items, req.coupons)
            except (PromoValidationError, ValueError) as exc:
                raise HTTPException(status_code=400, detail=str(exc))
            amounts = totals(order)
            return {
                "order_id": order_id(order),
                "subtotal_cents": cents(amounts["subtotal"]),
                "discount_cents": cents(amounts["discount"]),
                "payable_cents": cents(amounts["payable"]),
                "items": [{
                    "sku": item.sku,
                    "quantity": item.quantity,
                    "line_subtotal_cents": item.line_subtotal_cents,
                    "allocated_payable_cents": item.allocated_payable_cents,
                } for item in order.items],
            }

    @app.post("/api/orders/{order_id}/refund")
    def refund(order_id: int, req: RefundReq, request: Request):
        with request.app.state.SessionLocal() as db:
            try:
                return refund_order_item(db, order_id, req.sku, req.quantity)
            except RefundError as exc:
                raise HTTPException(status_code=400, detail=str(exc))

    @app.get("/api/orders/{order_id}")
    def get_order(order_id: int, request: Request):
        with request.app.state.SessionLocal() as db:
            o = db.query(Order).filter_by(id=order_id).first()
            if not o:
                raise HTTPException(status_code=404, detail="not_found")
            return {
                "order_id": o.id,
                "subtotal_cents": o.subtotal_cents,
                "discount_cents": o.discount_cents,
                "payable_cents": o.payable_cents,
                "refunded_cents": o.refunded_cents,
            }

    from app.reports.return_slips import router as return_slips
    app.include_router(return_slips)
    return app


app = create_app()
