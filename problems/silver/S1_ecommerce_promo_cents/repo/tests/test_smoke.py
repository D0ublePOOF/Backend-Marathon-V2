from fastapi.testclient import TestClient
from app.main import create_app


def test_smoke_simple_checkout():
    c = TestClient(create_app())
    c.post("/api/products", json={"sku": "TEE", "name": "T-Shirt", "unit_price_cents": 5000})
    c.post("/api/coupons", json={"code": "TEN", "coupon_type": "percent", "percent_off": 10})
    order = c.post("/api/orders/checkout", json={"items": [{"sku": "TEE", "quantity": 2}], "coupons": ["TEN"]})
    assert (order.status_code, order.json()["payable_cents"]) == (201, 9000)
