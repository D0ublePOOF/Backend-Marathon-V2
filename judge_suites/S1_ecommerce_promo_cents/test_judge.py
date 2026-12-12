import random
import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from race import burst


@pytest.fixture
def c(tmp_path):
    with TestClient(create_app("sqlite:///" + str(tmp_path / "cash.sqlite"))) as client:
        yield client


def product(c, sku, price):
    assert c.post("/api/products", json=dict(sku=sku, name=sku, unit_price_cents=price)).status_code == 201


def voucher(c, code, kind, **kw):
    assert c.post("/api/coupons", json=dict(code=code, coupon_type=kind, **kw)).status_code == 201


def pay(c, basket, *coupons):
    return c.post("/api/orders/checkout", json=dict(items=[dict(sku=k, quantity=q) for k, q in basket], coupons=coupons))


def test_counter_threshold(c):
    product(c, "A", 999)
    voucher(c, "counter", "fixed", amount_off_yuan="1.00", min_spend_yuan="10.00")
    assert pay(c, [("A", 1)], "counter").status_code == 400
    assert pay(c, [("A", 2)], "counter").json()["payable_cents"] == 1898


def test_old_till_receipt(c):
    for sku in ["X", "Y", "Z"]:
        product(c, sku, 7)
    voucher(c, "c", "fixed", amount_off_yuan="0.02")
    row = c.post("/counter/v1/sales", json={"lines": [{"stock": s, "units": 1} for s in "YXZ"], "vouchers": ["c"]}).json()
    assert row["lines"] == [{"stock": "Y", "net": 7}, {"stock": "X", "net": 6}, {"stock": "Z", "net": 6}]
    assert c.get("/counter/v1/daybook").json()[0]["outstanding"] == 19


def test_two_registers_return_one_sale(c):
    product(c, "A", 10)
    voucher(c, "c", "fixed", amount_off_yuan="0.01")
    oid = pay(c, [("A", 8)], "c").json()["order_id"]
    def credit():
        return c.post(f"/api/orders/{oid}/refund", json={"sku": "A", "quantity": 1})
    results = burst([credit] * 14)
    assert (sum(r.status_code == 200 for r in results), sum(r.json().get("refund_cents", 0) for r in results)) == (8, 79)
    assert c.get("/counter/v1/daybook").json()[-1]["outstanding"] == 0


def test_staff_selects_order_of_percentage_vouchers(c):
    product(c, "sample", 2)
    voucher(c, "quarter", "percent", percent_off=25)
    voucher(c, "half", "percent", percent_off=50)
    assert pay(c, [("sample", 1)], "quarter", "half").json()["payable_cents"] == 0
    assert pay(c, [("sample", 1)], "half", "quarter").json()["payable_cents"] == 1


def test_coupon_remainder_can_belong_to_later_line(c):
    product(c, "small", 2)
    product(c, "large", 5)
    voucher(c, "cut", "fixed", amount_off_yuan="0.02")
    row = pay(c, [("small", 1), ("large", 1)], "cut").json()
    assert [item["allocated_payable_cents"] for item in row["items"]] == [1, 4]


def order(c, amount, units=1):
    product(c, "stock", amount)
    return pay(c, [("stock", units)]).json()["order_id"]


def preview(c, oid, pairs):
    return c.post(f"/api/orders/{oid}/tender-preview", json={
        "channels": [{"name": name, "weight": weight} for name, weight in pairs]})


def test_ratio_products_stay_exact_beyond_native_integer_range(c):
    maximum = (1 << 63) - 1
    oid = order(c, maximum)
    shares = preview(c, oid, [("a", maximum - 1), ("b", maximum)]).json()["shares"]
    assert [x["cents"] for x in shares] == [maximum // 2, maximum // 2 + 1]


def test_reopened_till_returns_only_the_unpaid_refund_remainder_after_a_rejected_batch(c, tmp_path):
    product(c, "stock", 5)
    voucher(c, "two", "fixed", amount_off_yuan="0.02")
    oid = pay(c, [("stock", 3)], "two").json()["order_id"]
    path = f"/api/orders/{oid}/refund"
    assert c.post(path, json={"sku": "stock", "quantity": 1}).json()["refund_cents"] == 4
    before = c.get(f"/api/orders/{oid}").json()
    assert c.post(path, json={"sku": "stock", "quantity": 3}).status_code == 400
    assert c.get(f"/api/orders/{oid}").json() == before
    with TestClient(create_app("sqlite:///" + str(tmp_path / "cash.sqlite"))) as reopened:
        assert reopened.get("/counter/v1/daybook").json()[0]["outstanding"] == 9
        final = reopened.post(path, json={"sku": "stock", "quantity": 2})
        assert final.json()["refund_cents"] == 9
    assert c.get("/counter/v1/daybook").json()[0] == {
        "id": oid, "paid": 13, "credited": 13, "outstanding": 0}


def test_old_purse_sheet_preserves_the_cashier_order(c):
    oid = order(c, 19)
    sheet = c.post(f"/counter/v1/tenders/{oid}", json={"purses": [
        {"register": " B ", "parts": "02"}, {"register": "A", "parts": "3"}]}).json()
    assert sheet == {"sale": oid, "due": 19, "purses": [
        {"register": "B", "net": 8}, {"register": "A", "net": 11}]}
    assert c.post(f"/counter/v1/tenders/{oid}", json={"purses": [{"register": "A", "parts": 2}]}).status_code == 400


def return_ticket(client, oid, ticket, items):
    packet = {"ticket": ticket, "items": [{"sku": sku, "quantity": quantity} for sku, quantity in items]}
    response = client.post(f"/api/orders/{oid}/refund-slip", json=packet)
    return response.status_code, response.json()


def double_sale(c):
    product(c, "A", 8)
    product(c, "B", 7)
    voucher(c, "tiny", "fixed", amount_off_yuan="0.01")
    return pay(c, [("A", 3), ("B", 1)], "tiny").json()["order_id"]


def test_ticket_uses_prior_item_refunds_and_first_scan_order(c):
    oid = double_sale(c)
    assert c.post(f"/api/orders/{oid}/refund", json={"sku": "A", "quantity": 1}).json()["refund_cents"] == 7
    assert return_ticket(c, oid, " R-9 ", [("B", 1), ("A", 1), ("A", 1)]) == (201, {
        "order_id": oid, "ticket": "R-9", "lines": [{"sku": "B", "quantity": 1, "cents": 7},
        {"sku": "A", "quantity": 2, "cents": 16}], "refund_cents": 23, "total_refunded_cents": 30})
    assert c.get("/counter/v1/daybook").json()[-1]["outstanding"] == 0


def test_manual_return_rejection_leaves_all_lines_and_ticket_available(c):
    oid = double_sale(c)
    assert return_ticket(c, oid, "R", [("A", 2), ("B", 2)]) == (400, {"detail": "unavailable_line"})
    assert c.get(f"/api/orders/{oid}").json()["refunded_cents"] == 0
    assert c.get(f"/counter/v1/refund-slip/{oid}/R").status_code == 404
    status, corrected = return_ticket(c, oid, "R", [("A", 3), ("B", 1)])
    assert (status, corrected.get("refund_cents")) == (201, 30)


def test_ticket_reprint_recovers_issued_totals_after_another_register_posts(c):
    oid = double_sale(c)
    status, issued = return_ticket(c, oid, "A-7", [("B", 1), ("A", 1), ("A", 1)])
    assert status == 201
    c.post(f"/api/orders/{oid}/refund", json={"sku": "A", "quantity": 1})
    assert return_ticket(c, oid, "A-7", [("A", 2), ("B", 1)]) == (200, issued)
    assert c.get(f"/counter/v1/refund-slip/{oid}/A-7").json() == {
        "sale": oid, "slip": "A-7", "credit": 22, "to_date": 22,
        "rows": [{"stock": "B", "units": 1, "net": 7}, {"stock": "A", "units": 2, "net": 15}]}


def test_ticket_number_belongs_to_a_sale_and_a_different_order_can_reuse_it(c):
    product(c, "P", 9)
    first, second = [pay(c, [("P", qty)]).json()["order_id"] for qty in (4, 3)]
    assert return_ticket(c, first, "Desk", [("P", 1)])[0] == 201
    assert return_ticket(c, first, "Desk", [("P", 2)]) == (409, {"detail": "ticket_conflict"})
    assert return_ticket(c, second, "Desk", [("P", 2)])[0] == 201
    assert [c.get(f"/api/orders/{oid}").json()["refunded_cents"] for oid in (first, second)] == [9, 18]


def test_duplicate_ticket_from_two_registers_posts_one_credit(c):
    oid = double_sale(c)
    results = burst([lambda: return_ticket(c, oid, "Same", [("B", 1)]) for _ in range(3)])
    assert sorted(status for status, _ in results) == [200, 200, 201]
    assert c.get(f"/api/orders/{oid}").json()["refunded_cents"] == 7
