from concurrent.futures import ThreadPoolExecutor

from historical_contracts import gateway


def shipped(station, qty=8, sku="GLOVE"):
    station.register(qty + 3, sku)
    code, sale = station.hold("sale/" + sku, qty=qty, sku=sku)
    assert code == 201
    rid = sale["reservation_id"]
    assert station.end(rid, "confirm")[0] == 200
    return rid


def carton(rid, left, right, name="C"):
    return {"shipment": rid, "carton": name, "first": left, "last": right}


def decision(left, right, grade, name="C", **extra):
    return {"carton": name, "first": left, "last": right, "grade": grade, **extra}


def dock(site, bag, action, rows=None, ticket=None, sku="GLOVE"):
    body = None if rows is None else {"rows": rows}
    if ticket is not None:
        body["ticket"] = ticket
    return site.call(f"/api/dock/{sku}/{bag}/{action}", body)


def sheet(n, waiting, good=0, hold=0, scrap=0):
    return dict(received=n, waiting=waiting, good=good, hold=hold, scrap=scrap)


def open_bag(a, rid, left=3, right=8):
    assert dock(a, "A", "manifest", [carton(rid, left, right)]) == (200, sheet(right-left+1, right-left+1))


def test_arrival_requires_filed_shipment(sites):
    """一个仓位还有原预留，另一货号已出库；两者均不能证明本货号已实际发走，正确的发货票仍可入袋。"""
    a, b, _ = sites
    rid = shipped(a)
    other = shipped(a, sku="MASK")
    held = a.hold("extra")[1]["reservation_id"]
    actual = [dock(b, "A", "manifest", [carton(x, 1, 1)])[0] for x in (held, other, rid)]
    assert actual == [409, 409, 200]


def test_return_claim_shared_by_two_stations(sites):
    """同一发货单分给两个袋。两个站同时认领相交件号，只能签收一个，原单另一区间仍可给第三袋。"""
    a, b, _ = sites
    rid = shipped(a)
    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(dock, a, "A", "manifest", [carton(rid, 1, 4)])
        second = pool.submit(dock, b, "B", "manifest", [carton(rid, 4, 6)])
    assert sorted([first.result()[0], second.result()[0]]) == [200,409]
    assert dock(b, "C", "manifest", [carton(rid, 7, 8)])[0] == 200


def test_failed_manifest_releases_every_carton(sites):
    """到货清单后一箱引用已封走的原件号，整袋退回，另一袋随后能收走本次未签的第一箱。"""
    a, b, _ = sites
    rid = shipped(a)
    open_bag(a, rid, 6, 8)
    rejected = [carton(rid, 1, 4, "P"), carton(rid, 5, 7, "Q")]
    assert dock(b, "B", "manifest", rejected)[0] == 409
    assert dock(a, "B", "balance")[0] == 404
    assert dock(a, "C", "manifest", [carton(rid, 1, 5)]) == (200, sheet(5, 5))


def test_local_carton_coordinates_credit_stock_once(sites):
    """原单中段分装两箱，各从箱贴一号起验。多行合格件一次回仓，外站同时看到库存余额及单次修订。"""
    a, b, _ = sites
    rid = shipped(a)
    assert dock(a, "A", "manifest", [carton(rid, 2, 5, "X"), carton(rid, 6, 8, "Y")])[0] == 200
    before = a.call("/api/inventory/GLOVE")[1]["revision"]
    actual = dock(b, "A", "inspect", [decision(1,2,"good","Y"),decision(3,4,"good","X"),decision(1,1,"scrap","X")], "I")
    assert actual == (200, sheet(7,2,4,0,1))
    assert a.balance() == (7,0,4)
    assert a.call("/api/inventory/GLOVE")[1]["revision"] == before + 1


def test_reweigh_covers_adjacent_hold_slices(sites):
    """一张分检票把相邻暂存段分行填写，复验一次横跨两行，只转走领出的件数，余件另行复验。"""
    a, b, _ = sites
    rid = shipped(a)
    open_bag(a, rid)
    assert dock(a, "A", "inspect", [decision(1,2,"hold"),decision(3,6,"hold")],"H")[0] == 200
    actual = dock(b,"A","release",[decision(2,5,"good",parent="H")],"R")
    assert actual == (200, sheet(6,0,4,2))
    assert dock(a,"A","release",[decision(1,1,"scrap",parent="H")],"R2") == (200,sheet(6,0,4,1,1))
    assert a.balance() == (7,0,4)


def test_reweigh_obeys_parent_and_is_atomic(sites):
    """两张分检票都留有暂存件，一张复验票混入另一原票的件号时整票退回；改正原票可原号重交。"""
    a, b, _ = sites
    rid = shipped(a)
    open_bag(a,rid)
    assert dock(a,"A","inspect",[decision(1,3,"hold")],"H1")[0] == 200
    assert dock(a,"A","inspect",[decision(4,6,"hold")],"H2")[0] == 200
    rows = [decision(1,2,"good",parent="H1"), decision(4,5,"good",parent="H1")]
    assert dock(b,"A","release",rows,"R")[0] == 409
    assert a.balance() == (3,0,8)
    rows[1]["parent"] = "H2"
    assert dock(b,"A","release",rows,"R") == (200,sheet(6,0,4,2))


def test_filed_counterfoil_survives_reopen(sites):
    """换站重启后按另一个行序重印分检原票，手中是签发当时的袋账；当前袋账已包含复验结果。"""
    a, b, db = sites
    rid = shipped(a)
    open_bag(a,rid)
    rows = [decision(1,3,"hold"),decision(4,6,"scrap")]
    original = dock(b,"A","inspect",rows,"I")
    assert original == (200,sheet(6,0,0,3,3))
    assert dock(a,"A","release",[decision(1,1,"good",parent="I")],"Q")[0] == 200
    with gateway(db) as reopened:
        assert dock(reopened,"A","inspect",list(reversed(rows)),"I") == original
        assert dock(reopened,"A","balance") == (200,sheet(6,0,1,2,3))


def test_one_piece_cannot_leave_hold_twice(sites):
    """两站从同一张暂存票领有公共边界的两段件号，只能过账一份；未领走的一端还保留在原票。"""
    a, b, _ = sites
    rid = shipped(a)
    open_bag(a,rid)
    assert dock(a,"A","inspect",[decision(1,6,"hold")],"H")[0] == 200
    with ThreadPoolExecutor(2) as pool:
        f = pool.submit(dock,a,"A","release",[decision(2,4,"good",parent="H")],"P")
        g = pool.submit(dock,b,"A","release",[decision(4,6,"scrap",parent="H")],"Q")
    left, right = f.result(), g.result()
    assert sorted([left[0],right[0]]) == [200,409]
    assert dock(a,"A","balance") == (200,sheet(6,0,3,3) if left[0]==200 else sheet(6,0,0,3,3))


def test_return_ticket_namespace_and_bag_scope(sites):
    """复验和分检使用同一袋的票号簿，票种变化应退回；另一袋可用同号办理自己的分检。"""
    a, b, _ = sites
    rid = shipped(a)
    open_bag(a,rid,1,4)
    assert dock(b,"B","manifest",[carton(rid,5,8)])[0] == 200
    assert dock(a,"A","inspect",[decision(1,2,"hold")],"17")[0] == 200
    assert dock(b,"A","release",[decision(1,2,"good",parent="17")],"17")[0] == 409
    assert dock(b,"B","inspect",[decision(1,2,"good")],"17") == (200,sheet(4,2,2))
