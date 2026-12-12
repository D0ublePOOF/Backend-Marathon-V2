"""Exercise each costing decision through the two warehouse gateways."""

from fractions import Fraction
from itertools import groupby
from random import Random

from docks import request, successful


CASES = []


def register(check):
    CASES.append(check)
    return check


def expect(label, actual, expected, public_path=(), action="lot-view"):
    assert actual == expected, f"{label} expected={expected!r} actual={actual!r}"


class Counter:
    def __init__(self, service, tenant, stock):
        self.service = service
        self.tenant = "lot/" + tenant
        self.seq = 0
        self.ok("open", stock=stock)

    def ok(self, action, **body):
        return successful(self.service, action, self.tenant, **body)

    def ask(self, action, **body):
        return request(self.service, action, self.tenant, **body)

    def sale(self, order, units):
        self.ok("sale", order=order, units=units, unit_minor="1", rate="1")

    def refund(self, order, ref, units):
        self.ok("refund", order=order, return_ref=ref, units=units)

    def post(self, kind, ticket, month="2025-01", **fields):
        result = self.ok("lot-post", kind=kind, ticket=ticket, month=month, **fields)
        self.seq += 1
        expect(f"{ticket} receipt", result, {"ticket": ticket, "seq": self.seq}, action="lot-post")
        return self.seq

    def receive(self, ref, quantity, total, warehouse="E", **fields):
        return self.post("receive", ref, warehouse=warehouse, units=quantity, minor=str(total), **fields)

    def issue(self, ref, order, quantity, estimate=5, warehouse="E", **fields):
        return self.post("issue", ref, warehouse=warehouse, order=order, units=quantity, estimate=str(estimate), **fields)

    def put_back(self, ticket, ref, origin, units, **fields):
        return self.post("return", ticket, return_ref=ref, issue=origin, units=units, **fields)

    def book(self, warehouse="E", **fields):
        return self.ok("lot-book", warehouse=warehouse, **fields)

    def view(self, ref, **fields):
        return self.ok("lot-view", ticket=ref, **fields)


def expect_fields(label, row, expected, action="lot-view"):
    for name, value in expected.items():
        expect(label + "." + name, row.get(name), value, (name,), action)


def expect_layers(label, view, expected):
    rows = view.get("layers", [])
    expect(label + ".layers array", isinstance(rows, list), True, ("layers",))
    for i, (row, (source, units, pending)) in enumerate(zip(rows, expected)):
        expect(label + ".layers row", isinstance(row, dict), True, ("layers", i))
        for name, value in (("units", units), ("pending", pending), ("source", source)):
            expect(label + ".layers." + name, row.get(name), value, ("layers", i, name))
    expect(label + ".layers count", len(rows), len(expected), ("layers",))


def groups(units):
    return [(ref, len(list(pieces)), False) for ref, pieces in groupby(units)]


def range_cost(total, units, first, count):
    past = round(Fraction(total * first, units))
    through = round(Fraction(total * (first + count), units))
    return through - past


@register
def lot_split_picks_keep_original_rounding_positions(s):
    """一批采购被多次拆发时，每段取原批累计整分之差，整批发完后各单合计正好等于采购额。"""
    rng = Random(8129)
    runs = [(4, 6, [1, 1, 1, 1]), (999983, 987654321012345678909876543217,
                                   [499993, 17, 8601, 221999, 269373])]
    for _ in range(3):
        qty = rng.randint(13, 37)
        cuts = sorted(rng.sample(range(1, qty), 5))
        widths = [right - left for left, right in zip([0, *cuts], [*cuts, qty])]
        runs.append((qty, rng.randint(13, 137), widths))
    for run, (qty, price, widths) in enumerate(runs):
        c = Counter(s, f"split/{run}", {"E": qty})
        c.sale("S", qty)
        c.receive("P", qty, price)
        first = 0
        for i, width in enumerate(widths):
            ticket = f"out-{i}"
            c.issue(ticket, "S", width)
            expect(f"{ticket}.minor for [{first},{first + width})/{qty}", c.view(ticket).get("minor"),
                   str(range_cost(price, qty, first, width)), ("minor",))
            first += width
        expect_fields("fully issued lot", c.book(), {"cogs_minor": str(price), "stock_minor": "0"}, "lot-book")


@register
def lot_partial_return_follows_the_unreturned_issue_tail(s):
    """部分退件沿指定出库票从后往前逐件取，同票的后续退件跳过前次已退数量，包括批内位置。"""
    for run, sizes in enumerate(([2, 3, 1, 4], [1, 4, 2, 6, 3])):
        count = sum(sizes)
        c = Counter(s, f"unwind/{run}", {"E": count})
        c.sale("S", count)
        c.refund("S", "R", count)
        original = []
        for i, size in enumerate(sizes):
            ref = str(305821 + i)
            c.receive(ref, size, (4 + i) * size)
            original.extend([ref] * size)
        c.issue("D", "S", count)
        for i, width in enumerate([3, 4, count - 7]):
            ticket = f"r{i}"
            c.put_back(ticket, "R", "D", width)
            expected = [original.pop() for _ in range(width)]
            expect_layers(ticket, c.view(ticket), groups(expected))
    c = Counter(s, "return-slot", {"E": 4})
    c.sale("S", 4)
    c.refund("S", "R", 1)
    c.receive("P", 4, 2)
    c.issue("other", "S", 1)
    c.issue("D", "S", 3)
    c.put_back("one-back", "R", "D", 1)
    # Original unit costs are 0, 1, 1, 0. The last unit of D is the final zero.
    expect("one-back.minor for original slot 4", c.view("one-back").get("minor"), "0", ("minor",))


@register
def lot_readmitted_goods_join_the_live_fifo_tail(s):
    """退件以本次重新入仓的先后排队，先前未发完的层和中途到仓的采购批仍排在它前面。"""
    c = Counter(s, "readmission", {"E": 20})
    c.sale("S", 6)
    c.sale("next", 12)
    c.refund("S", "R", 6)
    c.receive("1004", 4, 20)
    c.receive("1008", 6, 42)
    c.issue("old-sale", "S", 4)
    c.issue("partial-middle", "S", 2)
    c.receive("1011", 2, 22)
    c.put_back("return-a", "R", "old-sale", 2)
    c.receive("1013", 1, 13)
    c.put_back("return-b", "R", "old-sale", 2)
    c.issue("picked", "next", 11)
    expected = ["1008"] * 4 + ["1011"] * 2 + ["1004"] * 2 + ["1013"] + ["1004"] * 2
    expect_layers("picked in readmission order", c.view("picked"), groups(expected))


@register
def lot_arrivals_cover_the_oldest_open_issue_positions(s):
    """来货先补同仓最早未清出库票，从其未补的位置续接，可以跨多张欠票后留下同批余货。"""
    c = Counter(s, "cover", {"E": 15, "W": 8})
    c.sale("S", 23)
    c.issue("e1", "S", 3, 2)
    c.issue("w1", "S", 5, 8, "W")
    c.issue("e2", "S", 5, 5)
    c.issue("e3", "S", 2, 7)
    c.receive("first", 4, 44)
    expect_layers("e1 after first delivery", c.view("e1"), [("first", 3, False)])
    expect_layers("e2 after first delivery", c.view("e2"), [("first", 1, False), ("e2", 4, True)])
    c.receive("west", 3, 27, "W")
    c.receive("second", 2, 26)
    c.receive("third", 6, 102)
    c.issue("surplus", "S", 2)
    for ref, expected in {
        "e2": [("first", 1, False), ("second", 2, False), ("third", 2, False)],
        "e3": [("third", 2, False)], "surplus": [("third", 2, False)],
        "w1": [("west", 3, False), ("w1", 2, True)],
    }.items():
        expect_layers(ref + " after split arrivals", c.view(ref), expected)

    rng = Random(79111)
    for run in range(3):
        sizes = [rng.randint(1, 5) for _ in range(5 + run)]
        c = Counter(s, f"cover-deck/{run}", {"E": sum(sizes)})
        c.sale("S", sum(sizes))
        cells = []
        for i, quantity in enumerate(sizes):
            ref = str(810100 + i)
            c.issue(ref, "S", quantity, 7 + i)
            cells.extend([(ref, ref, True)] * quantity)
        cursor = 0
        while cursor < len(cells):
            ref = str(901100 + cursor)
            count = rng.randint(2, 7)
            c.receive(ref, count, (17 + cursor) * count)
            for j in range(cursor, min(cursor + count, len(cells))):
                owner, _, _ = cells[j]
                cells[j] = (owner, ref, False)
            cursor += count
            for ticket in dict.fromkeys(row[0] for row in cells):
                positions = [(source, pending) for owner, source, pending in cells if owner == ticket]
                expected = [(source, len(list(group)), pending)
                            for (source, pending), group in groupby(positions)]
                expect_layers("supplier position deck " + ticket, c.view(ticket), expected)


@register
def lot_returned_provisional_units_still_await_supplier_cost(s):
    """垫发件虽已退回或再卖，供应商仍欠原票对应的实价。后到采购先补齐原欠票，不能拿净库存抵掉它。"""
    c = Counter(s, "pending-returns", {"E": 15})
    c.sale("S", 6)
    c.refund("S", "R", 4)
    c.sale("T", 3)
    c.issue("D", "S", 6, 9)
    c.put_back("r1", "R", "D", 2)
    c.put_back("r2", "R", "D", 2)
    c.issue("again", "T", 1, 19)
    expect_fields("before supplier", c.book(), {"pending_units": 6, "on_hand": -3}, "lot-book")
    c.receive("van", 3, 21)
    expect_fields("after first van", c.book(), {"pending_units": 3, "on_hand": 0}, "lot-book")
    c.receive("ferry", 4, 48)
    expect_fields("after ferry", c.book(), {"pending_units": 0, "on_hand": 4}, "lot-book")
    expect_layers("D after original debt fully met", c.view("D"), [("van", 3, False), ("ferry", 3, False)])


@register
def lot_missing_stock_uses_the_issue_estimate_until_matched(s):
    """一张出库票同时有已到批次和垫发件时，各用其价；新来货只替换已补的暂估件，未补件保留原票单价。"""
    c = Counter(s, "estimate", {"E": 7})
    c.sale("S", 7)
    c.receive("on-floor", 2, 16)
    c.issue("D", "S", 7, 13)
    row = c.view("D")
    expect_fields("D before delivery", row, {"minor": "81", "pending_units": 5})
    c.receive("later", 2, 6)
    row = c.view("D", station=1)
    expect_fields("D after delivery", row, {"minor": "61", "pending_units": 3})
    expect_fields("E after partial delivery", c.book(),
                  {"received_minor": "22", "cogs_minor": "61", "stock_minor": "-39"}, "lot-book")


@register
def lot_purchase_reprice_reaches_every_resale_generation(s):
    """采购改价沿实际退回、再发和分支逐级改成本；同件来回登记只在最终持有位置留下净成本。"""
    for run, (size, depths) in enumerate(((13, (11, 8, 6, 5, 3, 1)), (19, (18, 14, 13, 9, 8, 7, 5, 2)))):
        c = Counter(s, f"lineage/{run}", {"E": size + 12})
        c.sale("S0", size)
        c.receive("P", size, 5 * size)
        c.issue("I0", "S0", size)
        expected = {"I0": size}
        net_issued = size
        for i, count in enumerate(depths, 1):
            c.refund(f"S{i-1}", f"r{i}", count)
            c.put_back(f"back{i}", f"r{i}", f"I{i-1}", count)
            net_issued -= count
            c.sale(f"S{i}", count)
            c.issue(f"I{i}", f"S{i}", count)
            net_issued += count
            expected[f"back{i}"] = expected[f"I{i}"] = count
        # A second branch takes another piece of the first sale's remaining return entitlement.
        side = size - depths[0]
        c.refund("S0", "side-rma", side)
        c.put_back("side", "side-rma", "I0", side)
        expected["side"] = side
        net_issued -= side
        for i, price in enumerate((17, 3, 9)):
            c.post("reprice", f"vendor-{i}", receipt="P", minor=str(price * size))
            for ticket, count in expected.items():
                expect_fields(f"{ticket} at supplier unit cost {price}", c.view(ticket), {"minor": str(price * count)})
            expect_fields("E.current", c.book(),
                          {"cogs_minor": str(net_issued * price), "stock_minor": str((size - net_issued) * price)},
                          "lot-book")

    # A whole, even increment per unit changes the value of every original position by the same amount,
    # including exact half-cent ties. Track the units on the filed voucher through several mixed trades.
    c = Counter(s, "mixed-lineage", {"E": 60})
    for order, qty in (("S", 9), ("T", 3), ("U", 5), ("V", 6), ("Z", 4)):
        c.sale(order, qty)
        c.refund(order, "R-" + order, qty)
    roots = {"101": (3, 5), "202": (4, 11), "303": (4, 13), "404": (5, 22)}
    c.receive("101", *roots["101"])
    c.receive("202", *roots["202"])
    c.issue("s", "S", 9)
    c.put_back("r-s", "R-S", "s", 5)
    c.issue("t", "T", 3)
    c.put_back("r-t", "R-T", "t", 2)
    c.receive("303", *roots["303"])
    c.issue("u", "U", 5)
    c.put_back("r-u", "R-U", "u", 4)
    c.put_back("r-s2", "R-S", "s", 2)
    c.issue("v", "V", 6)
    c.receive("404", *roots["404"])
    c.put_back("r-v", "R-V", "v", 3)
    c.issue("z", "Z", 4)
    tickets = ("s", "r-s", "t", "r-t", "u", "r-u", "r-s2", "v", "r-v", "z")
    for i, ref in enumerate(("303", "202", "404", "101")):
        before = {ticket: c.view(ticket) for ticket in tickets}
        units, total = roots[ref]
        difference = (i + 3) * 2
        c.post("reprice", f"adjust-{i}", receipt=ref, minor=str(total + difference * units))
        for ticket, voucher in before.items():
            related = sum(r["units"] for r in voucher["layers"] if r["source"] == ref and not r["pending"])
            expect_fields(f"{ticket} after changing source {ref}", c.view(ticket),
                          {"minor": str(int(voucher["minor"]) + difference * related)})


@register
def lot_voiding_an_old_advice_removes_it_from_future_fallbacks(s):
    """先撤被覆盖的更正，当前采购价不动；再撤后一张时跨过已撤祖先，直到最后有效价或原采购价。"""
    c = Counter(s, "void-history", {"E": 3})
    c.receive("P", 3, 31)
    active = []
    instructions = [("new", "a", 44), ("new", "b", 38), ("new", "c", 47), ("new", "d", 52),
                    ("void", "b", 0), ("void", "c", 0), ("void", "d", 0), ("new", "e", 71),
                    ("void", "a", 0), ("new", "f", 40), ("void", "e", 0), ("void", "f", 0)]
    for step, (act, name, value) in enumerate(instructions):
        if act == "new":
            c.post("reprice", name, receipt="P", minor=str(value))
            active.append((name, value))
        else:
            c.post("void", "void-" + name, correction=name)
            active = [(ref, price) for ref, price in active if ref != name]
        expected = active[-1][1] if active else 31
        expect_fields(f"P after step {step+1} {act} {name}", c.view("P"), {"minor": str(expected)})


def expect_periods(label, book, expected):
    rows = book.get("periods", [])
    expect(label + ".periods array", isinstance(rows, list), True, ("periods",), "lot-book")
    indexed = {r.get("month"): r for r in rows if isinstance(r, dict)}
    for i, (month, bought, sold) in enumerate(expected):
        for name, value in (("received_minor", bought), ("cogs_minor", sold)):
            # An absent period has no postings. Row presence and order are also checked below.
            actual = indexed[month].get(name) if month in indexed else "0"
            expect(f"{label}.{month}.{name}", actual, value, ("periods", i, name), "lot-book")
    expect(label + ".period count", len(rows), len(expected), ("periods",), "lot-book")
    for i, (month, _, _) in enumerate(expected):
        expect(label + ".month", rows[i].get("month"), month, ("periods", i, "month"), "lot-book")


@register
def lot_each_cost_delta_respects_its_own_original_period(s):
    """一笔成本变化分别追到各原票月份。未封的回原期，已封的落到首个开放月，再封月也不移动既有分录。"""
    c = Counter(s, "period-cut", {"E": 5, "W": 2})
    c.sale("S", 7)
    c.receive("P", 4, 40, month="2024-12")
    c.issue("old", "S", 2, month="2024-12")
    c.issue("open-month", "S", 1, month="2025-03")
    c.issue("west-old", "S", 2, 3, "W", month="2024-12")
    c.post("close", "year-end", month="2024-12")
    c.post("reprice", "invoice", receipt="P", minor="60", month="2025-04")
    expect_periods("E after April price", c.book(),
           [("2024-12", "40", "20"), ("2025-01", "20", "10"), ("2025-03", "0", "15")])
    c.post("close", "through-feb", month="2025-02")
    c.post("reprice", "credit", receipt="P", minor="36", month="2025-07")
    c.receive("west-real", 2, 10, "W", month="2025-09")
    expect_periods("E after second close and July price", c.book(),
           [("2024-12", "40", "20"), ("2025-01", "20", "10"), ("2025-03", "-24", "-3")])
    expect_periods("W original delta and delivery", c.book("W"),
           [("2024-12", "0", "6"), ("2025-03", "0", "4"), ("2025-09", "10", "0")])


@register
def lot_old_editions_retain_only_then_known_cost_applications(s):
    """补票、改价可以晚交且月份更早。按成本序号跨柜重印，应保留当时的暂估位置、来源、单价与分期账。"""
    c = Counter(s, "editions", {"E": 9})
    c.sale("S", 7)
    c.issue("D", "S", 7, 3, month="2025-03")
    editions = []

    def file_copy():
        editions.append((c.seq, c.view("D"), c.book()))

    file_copy()
    c.receive("late-one", 3, 24, month="2025-01")
    file_copy()
    c.post("reprice", "price", receipt="late-one", minor="30", month="2025-02")
    file_copy()
    c.post("close", "cut", month="2025-02")
    c.receive("late-two", 4, 44, month="2025-05")
    c.post("void", "cancel", correction="price", month="2025-03")
    c.service.restart(1)
    for seq, original_view, original_book in editions:
        expect(f"D as_of={seq} then-known source and cost", c.view("D", as_of=seq, station=1), original_view)
        expect(f"E as_of={seq} then-known booked periods", c.book(as_of=seq, station=1), original_book, action="lot-book")
    expect("delivery did not yet exist at cut 1", c.ask("lot-view", ticket="late-one", as_of=1),
           (404, {"error": "lot_source"}))


@register
def lot_return_application_checks_the_rma_warehouse_and_issue_room(s):
    """退件要同时占指定出库票与原退款实际入仓的余额；同退款在另一仓的件数和另一张出库票的余额均不可借用。"""
    c = Counter(s, "return-authority", {"E": 4, "W": 4})
    c.sale("S", 8)
    c.refund("S", "R1", 5)
    c.refund("S", "R2", 3)
    moves = c.ok("report", report="movement")["rows"]
    count = {r["warehouse"]: r["units"] for r in moves if r["reason"] == "return" and r["ref"] == "R1"}
    # The source is the physically recorded RMA, even for migrated outlets with a different pick order.
    expect("R1 recorded warehouse quantities", sorted(count.values()), [1, 4], ("rows",), "report")
    small, full = sorted(count, key=count.get)
    c.issue("one", "S", 1, warehouse=small)
    c.issue("three", "S", 3, warehouse=small)
    c.issue("other-warehouse", "S", 4, warehouse=full)
    c.put_back("first", "R1", "one", 1)
    bad = {"kind": "return", "ticket": "remaining", "month": "2025-01", "return_ref": "R1",
           "issue": "three", "units": 2}
    expect("R1 at its exhausted warehouse", c.ask("lot-post", **bad), (409, {"error": "lot_quantity"}), action="lot-post")
    expect("already fully used issue on R2", c.ask("lot-post", **dict(bad, return_ref="R2", issue="one", units=1)),
           (409, {"error": "lot_quantity"}), action="lot-post")
    c.put_back("remaining", "R2", "three", 2)
    c.put_back("other-half", "R1", "other-warehouse", 4)
    expect_fields("R1 original warehouse still claimable", c.view("other-half"), {"warehouse": full, "units": 4})


@register
def lot_concurrent_claims_share_the_real_dispatch_allowance(s):
    """不同票号并发申请同销售、同仓的剩余实发数量，只受理额度装得下的票；败方可以按余量纠正重交。"""
    c = Counter(s, "dispatch-claim", {"E": 6, "W": 5})
    c.sale("S", 11)
    c.receive("E0", 6, 36)
    c.issue("first", "S", 1)
    base = {"tenant": c.tenant, "kind": "issue", "month": "2025-01", "warehouse": "E",
            "order": "S", "units": 4, "estimate": "3"}
    tickets = ["counter-a", "counter-b"]
    calls = [("lot-post", dict(base, ticket=ref), "v3", i) for i, ref in enumerate(tickets)]
    replies = c.service.simultaneous(calls)
    ordered = sorted(replies, key=lambda r: r[0])
    expect("one excess dispatch claim", ordered[1], (409, {"error": "lot_quantity"}), action="lot-post")
    expect("one accepted dispatch claim", ordered[0][0], 200, action="lot-post")
    for ref, (status, body) in zip(tickets, replies):
        if status == 200:
            c.seq += 1
            expect("winning issue receipt", body, {"ticket": ref, "seq": c.seq}, action="lot-post")
        else:
            expect("losing issue reason", body, {"error": "lot_quantity"}, action="lot-post")
            retry = ref
    c.issue(retry, "S", 1, 3)
    c.issue("other-allowance", "S", 5, 3, "W")
    expect_fields("E warehouse costed units", c.book(), {"on_hand": 0}, "lot-book")
    expect_fields("W independent dispatch allowance", c.view("other-allowance"), {"units": 5})
