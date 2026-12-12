from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
from http.client import HTTPConnection
import json
import os
from queue import Queue
import random
import sqlite3
import subprocess
import sys
from threading import Thread

import pytest


class Station:
    def __init__(self, port):
        self.port = port

    def call(self, route, body=None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
            conn.request("GET" if body is None else "POST", route, data, {"Content-Type": "application/json"})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def register(self, total, sku="GLOVE"):
        status, _ = self.call("/api/inventory", {"sku": sku, "total_stock": total})
        assert status == 201

    def hold(self, key, qty=1, ttl=10, now=100, sku="GLOVE"):
        return self.call("/api/reservations", dict(sku=sku, user_id="買い手", receipt=key,
                                                   qty=qty, ttl_seconds=ttl, now=now))

    def end(self, rid, action):
        return self.call("/api/reservations/" + rid + "/" + action, {})

    def balance(self):
        code, rows = self.call("/reports/balance/GLOVE")
        assert code == 200
        return tuple(rows[0][k] for k in ("available", "reserved", "sold"))


@contextmanager
def gateway(database=None):
    command = ["node", "__hidden_judge__/fixture.cjs"] if database is None else ["node", "gateway/server.js", str(database)]
    child = subprocess.Popen(command, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, encoding="utf-8",
                             env=os.environ | {"STOCK_PYTHON": sys.executable, "STOCK_POSTING_WORKERS": "1"})
    ready = Queue()
    Thread(target=lambda: ready.put(child.stdout.readline()), daemon=True).start()
    try:
        port = json.loads(ready.get(timeout=4))["port"]
        yield Station(port)
    finally:
        child.stdin.close()
        try:
            child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=2)
        child.stdout.close()


@pytest.fixture(scope="session")
def hosts():
    with gateway() as first, gateway() as second:
        yield first, second


@pytest.fixture
def sites(hosts, tmp_path):
    database = tmp_path / "两个站点.sqlite"
    first, second = hosts
    for site in hosts:
        assert site.call("/fixture/reset", {"database": str(database)}) == (200, {"ready": True})
    try:
        yield first, second, database
    finally:
        for site in hosts:
            assert site.call("/fixture/reset", {}) == (200, {"ready": False})


def burst(function, count):
    pool = ThreadPoolExecutor(max_workers=min(count, 12))
    futures = [pool.submit(function, i) for i in range(count)]
    try:
        _, pending = wait(futures, timeout=4)
        assert not pending, "Concurrent postings did not finish within four seconds"
        return [f.result() for f in futures]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def test_last_items_shared_between_stations(sites):
    a, b, _ = sites
    a.register(7)
    codes = burst(lambda i: (a, b)[i % 2].hold(f"sale-{i}")[0], 24)
    assert (codes.count(201), codes.count(409), b.balance()) == (7, 17, (0, 7, 0))


def test_station_reads_after_remote_ship_and_return(sites):
    a, b, _ = sites
    a.register(12)
    assert a.call("/api/inventory/GLOVE")[1]["available"] == 12
    first = b.hold("one", 3)[1]["reservation_id"]
    second = b.hold("two", 2)[1]["reservation_id"]
    assert b.end(first, "confirm")[0] == 200
    assert b.end(second, "cancel")[0] == 200
    assert a.call("/counter/v1/stock/GLOVE")[1] == {"item":"GLOVE","free":9,"onHold":0,"sent":3}
    assert a.balance() == (9, 0, 3)


def test_receipt_payload_survives_reopen(sites):
    a, b, path = sites
    a.register(40)
    _, first = a.hold("pay:001/界", 4)
    assert b.end(first["reservation_id"], "confirm")[0] == 200
    with gateway(path) as restarted:
        code, row = restarted.hold("pay:001/界", 4, now=900)
        assert (code, row["status"], row["expires_at"], row["reservation_id"]) == (201,"confirmed",110,first["reservation_id"])
        assert [restarted.hold("pay:001/界", qty, ttl)[0] for qty, ttl in [(5,10),(4,9)]] == [409,409]
    assert b.balance() == (36,0,4)


def test_parallel_reverse_receipts(sites):
    a, b, db_path = sites
    a.register(11)
    rid = a.hold("ticket", 8)[1]["reservation_id"]
    codes = burst(lambda i: (a,b)[i % 2].end(rid, "cancel")[0], 16)
    assert (codes.count(200),codes.count(409),b.balance()) == (1,15,(11,0,0))


def test_expiration_endpoint_includes_its_clock_tick(sites):
    a, b, _ = sites
    a.register(12)
    one = a.hold("before", 1, ttl=2)[1]["reservation_id"]
    two = b.hold("on", 2, ttl=3)[1]["reservation_id"]
    b.hold("after", 3, ttl=4)
    assert a.call("/api/reservations/expire", {"now":100})[1]["expired_count"] == 0
    response = b.call("/api/reservations/expire", {"now":103})[1]
    assert (set(response["expired_ids"]), response["expired_count"]) == ({one,two},2)
    assert a.call("/api/reservations/expire", {"now":103})[1]["expired_count"] == 0
    assert b.balance() == (9,3,0)


def test_scanner_and_web_reconcile_same_receipt(sites):
    a, b, _ = sites
    a.register(100)
    for index, (pack,size) in enumerate([("each",1),("pair",2),("inner",6),("carton",12)]):
        key = f"store-{index}"
        response, label = a.call("/counter/v1/picks", {"item":"GLOVE","customer":"買い手","reference":key,
                                 "cases":2,"pack":pack,"at":71,"holdSeconds":10})
        code, row = b.hold(key, 2*size, now=100)
        assert (response, label["units"], label["lane"], code, row.get("reservation_id"), label["cutoff"]) == (
            201,2*size,"PICK",201,label["pick_id"],81)
    assert b.balance() == (58,42,0)


def test_seeded_shifts_match_independent_closeout(sites):
    a, b, _ = sites
    a.register(53)
    rng = random.Random(77291)
    available, held, sold = 53,0,0
    active = []
    expected = {}
    for i in range(96):
        site = (a,b)[i%2]
        if active and rng.randrange(4) == 0:
            rid, qty = active.pop(rng.randrange(len(active)))
            action = rng.choice(["confirm","cancel"])
            assert site.end(rid, action)[0] == 200
            held -= qty
            if action == "confirm":
                sold += qty
            else:
                available += qty
            expected[rid] = ({"confirm":"confirmed","cancel":"cancelled"}[action], qty)
        else:
            qty = rng.randint(1,9)
            code, row = site.hold(f"shift:{i}", qty)
            assert code == (201 if qty <= available else 409)
            if code == 201:
                available -= qty
                held += qty
                active.append((row["reservation_id"],qty))
                expected[row["reservation_id"]] = ("reserved",qty)
    assert b.balance() == (available,held,sold)
    rows = a.call("/reports/closeout/GLOVE")[1]
    for line in rows:
        values = [qty for state,qty in expected.values() if state == line["status"]]
        assert (line["receipts"], line["units"]) == (len(values),sum(values))
    assert sum(row["receipts"] for row in rows) == len(expected)


def test_terminal_scan_keeps_receipt_identity(sites):
    a, b, _ = sites
    a.register(11)
    first = a.hold("closed", 3)[1]["reservation_id"]
    b.call("/api/reservations/expire", {"now":111})
    assert [a.end(first, action)[0] for action in ["confirm","cancel"]] == [409,409]
    assert b.hold("closed",3)[1]["status"] == "expired"
    assert a.balance() == (11,0,0)


def sheet(station, name, revision, lines, *, sku="GLOVE", cutoff=None, counter=False):
    if counter:
        endpoint = f"/counter/v1/handovers/{sku}"
        payload = {"book": name, "revision": revision, "tickets": [
            {"pick": rid, "choice": {"confirm": "SHIP", "cancel": "VOID"}[action]}
            for rid, action in lines
        ]}
    else:
        endpoint = f"/api/handovers/{sku}"
        payload = {"sheet": name, "expected_revision": revision, "items": [
            {"reservation_id": rid, "action": action} for rid, action in lines
        ]}
    if cutoff is not None:
        payload["cutoff"] = cutoff
    return station.call(endpoint, payload)


def test_sheet_replays_historic_balance_across_stations_and_entry_points(sites):
    a, b, _ = sites
    a.register(13)
    first = a.hold("case-A", qty=3)[1]["reservation_id"]
    second = b.hold("case-B", qty=4)[1]["reservation_id"]
    lines = [(first, "confirm"), (second, "cancel")]
    status, saved = sheet(a, "Book/初", 3, lines)
    assert status == 200
    assert saved["balance"] == {"revision": 5, "available": 10, "reserved": 0, "sold": 3}
    assert b.hold("next-shift")[0] == 201
    assert sheet(b, "Book/初", 3, lines, counter=True) == (200, saved)
    assert sheet(a, "Book/初", 3, list(reversed(lines)))[0] == 409
    assert sheet(a, "Book/初", 3, lines, cutoff=101)[0] == 409
    assert a.balance() == (9, 1, 3)


def test_failed_sheet_leaves_both_stations_and_skus_unchanged(sites):
    a, b, _ = sites
    a.register(9)
    b.register(8, "BOOT")
    local = a.hold("current", qty=2)[1]["reservation_id"]
    foreign = b.hold("neighbor", qty=3, sku="BOOT")[1]["reservation_id"]
    assert sheet(a, "wrong-dock", 2, [(local, "confirm"), (foreign, "cancel")])[0] == 409
    assert a.balance() == (7, 2, 0)
    assert b.hold("neighbor", qty=3, sku="BOOT")[1]["status"] == "reserved"
    assert sheet(b, "wrong-dock", 2, [(local, "confirm")])[0] == 200


def test_parallel_sheet_and_cutoff_only_close_one_revision(sites):
    a, b, _ = sites
    a.register(19)
    b.register(12, "BOOT")
    local = a.hold("ship", qty=3)[1]["reservation_id"]
    due = b.hold("due", qty=2, ttl=3)[1]["reservation_id"]
    b.hold("future", qty=4, ttl=4)
    b.hold("foreign", qty=6, sku="BOOT", ttl=2)
    results = burst(lambda i: sheet((a,b)[i % 2], f"sheet-{i}", 4,
                                    [(local, "confirm")], cutoff=103), 12)
    accepted = [result for code, result in results if code == 200]
    assert len(accepted) == 1 and sum(code == 409 for code, _ in results) == 11
    assert accepted[0]["recovered"] == [due]
    assert accepted[0]["balance"] == {"revision": 6, "available": 12, "reserved": 4, "sold": 3}
    assert b.hold("foreign", qty=6, sku="BOOT", ttl=2)[1]["status"] == "reserved"


def test_invalid_legacy_revision_and_duplicate_lines_are_rejected_before_post(sites):
    a, b, _ = sites
    a.register(9)
    rid = a.hold("paper", qty=2)[1]["reservation_id"]
    assert sheet(a, "sheet-1", "2", [(rid, "confirm")], counter=True)[0] == 422
    assert sheet(b, "sheet-1", 2, [(rid, "cancel"), (rid, "confirm")])[0] == 422
    assert b.balance() == (7, 2, 0)
    assert sheet(b, "sheet-1", 2, [(rid, "confirm")], counter=True)[0] == 200



def stage(station, sheet, revision, lines, *, now=100, expires=None):
    plan = {"sheet": sheet, "expected_revision": revision, "now": now, "items": [
        {"reservation_id": rid, "action": action} for rid, action in lines
    ]}
    if expires is not None:
        plan["expires_at"] = expires
    return station.call("/api/handovers/GLOVE/staged", plan)


def read_stage(station, sheet, etag=None):
    conn = HTTPConnection("127.0.0.1", station.port, timeout=3)
    try:
        conn.request("GET", f"/api/handovers/GLOVE/staged/{sheet}", headers={"If-None-Match": etag} if etag else {})
        response = conn.getresponse()
        data = response.read()
        return response.status, response.getheader("ETag"), json.loads(data) if data else None
    finally:
        conn.close()


def test_cross_desk_stage_etag_tracks_persisted_result(sites):
    a, b, _ = sites
    a.register(8)
    rid = a.hold("sale", 2)[1]["reservation_id"]
    assert stage(a, "initial", 2, [(rid, "confirm")])[0] == 200
    _, old_tag, old = read_stage(a, "initial")
    assert old["state"] == "ready" and old_tag
    assert read_stage(b, "initial", old_tag) == (304, old_tag, None)
    status, close = b.call("/counter/v1/handovers/GLOVE/staged/initial/close", {"at": 106})
    assert status == 200
    status, new_tag, new = read_stage(a, "initial", old_tag)
    assert status == 200
    assert (new["state"], new["events"]) == ("applied", 2)
    assert new_tag != old_tag
    assert new["confirmation"] == close["confirmation"]
    rows = a.call("/api/handovers/GLOVE/staged/initial/timeline")[1]
    assert [(row["by"], row["event"], row["at"]) for row in rows] == [
        ("web", "staged", 100), ("counter", "applied", 106),
    ]
    assert b.call("/reports/staged-audit-gaps/GLOVE") == (200, [])


def test_ready_batches_classify_expiry_and_operational_conflicts(sites):
    a, b, _ = sites
    a.register(13)
    b.register(8, "BOOT")
    local, foreign = a.hold("local", 4)[1]["reservation_id"], b.hold("foreign", 2, sku="BOOT")[1]["reservation_id"]
    assert stage(a, "timed", 2, [(local, "confirm")], expires=107)[0] == 200
    assert stage(a, "mixed", 2, [(local, "confirm"), (foreign, "cancel")])[0] == 200
    assert stage(b, "ready", 2, [(local, "cancel")])[0] == 200
    assert b.call("/api/handovers/GLOVE/staged/timed/close", {"now": 107})[0] == 410
    status, result = a.call("/api/handovers/GLOVE/staged/recover", {"now": 107})
    assert status == 200
    assert [(row["sheet"], row["state"]) for row in result["plans"]] == [
        ("timed", "expired"), ("mixed", "blocked"), ("ready", "applied"),
    ]
    assert a.balance() == (13, 0, 0)
    assert b.hold("foreign", 2, sku="BOOT")[1]["status"] == "reserved"
    assert a.call("/api/handovers/GLOVE/staged/recover", {"now": 107}) == (200, {"plans": []})
    assert b.call("/reports/staged-conflicts/GLOVE")[1][0]["sheet"] == "mixed"


def test_stage_command_replay_keeps_first_desk_and_revision(sites):
    a, b, path = sites
    a.register(8)
    rid = a.hold("sale", 3)[1]["reservation_id"]
    assert stage(b, "old-version", 1, [(rid, "confirm")])[0] == 409
    status, initial = stage(a, "receiving", 2, [(rid, "confirm")], expires=112)
    assert status == 200
    with gateway(path) as restarted:
        body = {"book": "receiving", "revision": 2, "at": "101", "expiresAt": "112",
                "tickets": [{"pick": rid, "choice": "SHIP"}]}
        assert restarted.call("/counter/v1/handovers/GLOVE/staged", body) == (200, initial)
        body["expiresAt"] = "113"
        assert restarted.call("/counter/v1/handovers/GLOVE/staged", body)[0] == 409
        assert restarted.call("/counter/v1/handovers/GLOVE/staged/receiving/close", {"at": "109"})[0] == 200
    assert a.balance() == (5, 0, 3)


def test_two_staged_closes_cannot_rebase_each_other(sites):
    a, b, _ = sites
    a.register(10)
    first, second = a.hold("first", 2)[1]["reservation_id"], b.hold("second", 3)[1]["reservation_id"]
    for label, rid in [("one", first), ("two", second)]:
        assert stage(a, label, 3, [(rid, "confirm")])[0] == 200
    results = burst(lambda i: (a, b)[i].call("/api/handovers/GLOVE/staged/" + ("one", "two")[i] + "/close", {"now": 102}), 2)
    assert sorted(code for code, _ in results) == [200, 409]
    assert len(a.call("/reports/staged-snapshot-balance/GLOVE")[1]) == 1
    assert read_stage(b, "one")[2]["state"] != read_stage(a, "two")[2]["state"]



def test_immediate_desk_shares_single_staged_transaction(sites):
    a, b, _ = sites
    a.register(7)
    rid = a.hold("shared", 2)[1]["reservation_id"]
    assert stage(a, "crossing", 2, [(rid, "confirm")], expires=111)[0] == 200
    base = "/counter/v1/handovers/GLOVE"
    ticket = {"book": "crossing", "revision": 2, "at": 105, "tickets": [{"choice": "VOID", "pick": rid}]}
    assert b.call(base, ticket)[0] == 409
    ticket["tickets"][0]["choice"] = "SHIP"
    status, confirmation = b.call(base, ticket)
    assert status == 200 and confirmation["balance"] == {"revision": 3, "available": 5, "reserved": 0, "sold": 2}
    result = read_stage(a, "crossing")[2]
    assert (result["state"], result["confirmation"]) == ("applied", confirmation)
    assert a.call("/api/handovers/GLOVE/staged/recover", {"now": 111}) == (200, {"plans": []})
    audit = b.call("/reports/staged-transfer-audit/GLOVE")[1]
    assert audit == [{"sheet": "crossing", "started_at_desk":"web", "settled_by_desk":"counter", "event":"applied", "settled_at":105}]



def test_completed_immediate_sheet_can_enter_the_audit_plan_without_duplicate_posting(sites):
    a, b, _ = sites
    a.register(9)
    rid = a.hold("historical", 3)[1]["reservation_id"]
    status, saved = sheet(a, "day-zero", 2, [(rid, "confirm")])
    assert status == 200
    assert stage(a, "day-zero", 2, [(rid, "cancel")], now=120)[0] == 409
    status, archived = stage(b, "day-zero", 2, [(rid, "confirm")], now=120)
    assert status == 200
    assert (archived["state"], archived["confirmation"]) == ("applied", saved)
    assert a.balance() == (6, 0, 3)

def cut_url(sku="GLOVE", cut="night"):
    return f"/api/ledgers/{sku}/cuts/{cut}"


def cut_read(station, url, headers=None):
    conn = HTTPConnection("127.0.0.1", station.port, timeout=3)
    try:
        conn.request("GET", url, headers=headers or {})
        response = conn.getresponse()
        return response.status, response.getheader("ETag"), response.read()
    finally:
        conn.close()


def test_cut_records_registered_position(sites):
    """建仓后无分类和空结算分类都能封卷，through 都取该 SKU 的最新流水序号。无分类回执保留 null，空分类第一页没有行。"""
    a, _, _ = sites
    a.register(7)
    last = a.call("/api/ledgers/GLOVE")[1]["cursor"]
    assert a.call(cut_url(), {}) == (201, dict(sku="GLOVE", cut="night", kind=None, through=last))
    _, filtered = a.call(cut_url(cut="no-settlements"), {"kind":"settlement"})
    assert filtered["through"] == last > 0
    assert a.call(cut_url(cut="no-settlements"))[1]["rows"] == []


def test_cut_retry_uses_filed_watermark(sites):
    """封卷后又有人预留，从另一仓门按原分类重发卷号，仍返回 200 和首次的 through。"""
    a, b, _ = sites
    a.register(9)
    _, original = a.call(cut_url(), {})
    b.hold("after")
    assert b.call(cut_url(), {}) == (200, original)


def test_cut_conflicting_category_is_atomic(sites):
    """同一 SKU 的卷号已经按 reservation 封卷，再按 balance 提交同号返回 409；读取时仍是原分类。"""
    a, b, _ = sites
    a.register(8)
    a.call(cut_url(), {"kind": "reservation"})
    assert b.call(cut_url(), {"kind": "balance"})[0] == 409
    assert b.call(cut_url())[1]["kind"] == "reservation"


def test_cut_invalid_filter_does_not_reserve_name(sites):
    """已知 SKU 的新卷号读取为 404。使用未登记的分类封卷返回 422，纠正后仍可用原编号第一次封卷。"""
    a, _, _ = sites
    a.register(8)
    assert a.call(cut_url())[0] == 404
    assert a.call(cut_url(), {"kind":"bin"})[0] == 422
    assert a.call(cut_url(), {"kind":"registration"})[0] == 201


def test_imported_shortfall_preserves_open_reservation(sites):
    """冷库导入的余额已不含这张预留，另一仓门确认返回 409。原预留可按同号查回 reserved，结算流水没有这张票。"""
    a, b, path = sites
    a.register(11)
    rid = a.hold("recovered", 4)[1]["reservation_id"]
    with sqlite3.connect(path) as db:
        db.execute("UPDATE inventory SET available=total_stock, reserved=0 WHERE sku='GLOVE'")
    assert b.end(rid, "confirm")[0] == 409
    assert a.hold("recovered", 4)[1]["status"] == "reserved"
    events = b.call("/api/ledgers/GLOVE?kind=settlement")[1]["rows"]
    assert all(row["subject"] != rid for row in events)


def test_cut_name_is_local_to_sku(sites):
    """两个 SKU 可以用相同卷号和不同分类，分别读取自己的回执和流水。"""
    a, _, _ = sites
    a.register(4)
    a.register(3, "BOOT")
    a.call(cut_url(), {"kind":"registration"})
    a.call(cut_url("BOOT"), {})
    assert [a.call(cut_url(sku))[1]["sku"] for sku in ("GLOVE","BOOT")] == ["GLOVE","BOOT"]


def test_cut_excludes_new_postings(sites):
    """GET 封卷只能读到首次 POST 时已经落账的行。封卷后其他站点提交的预留仍在实时流水中可见。"""
    a, b, _ = sites
    a.register(6)
    a.call(cut_url(), {})
    b.hold("later")
    assert [r["kind"] for r in a.call(cut_url())[1]["rows"]] == ["registration"]
    assert any(r["kind"] == "reservation" for r in b.call("/api/ledgers/GLOVE")[1]["rows"])


def test_cut_filtered_lookahead_is_bounded(sites):
    """封卷分类按序号分页，只有卷内仍有同类行才报 more。在最后一行之后再查，原游标保留，结果为空，后来的同类流水不进入旧卷。"""
    a, _, _ = sites
    a.register(5)
    a.hold("one")
    a.hold("two")
    a.call(cut_url(), {"kind":"reservation"})
    a.hold("future")
    first = a.call(cut_url()+"?limit=1")[1]
    last = a.call(cut_url()+"?limit=1&after="+str(first["cursor"]))[1]
    assert (first["more"],last["more"],len(last["rows"])) == (True,False,1)
    tail = a.call(cut_url()+"?limit=1&after="+str(last["cursor"]))[1]
    assert (tail["cursor"], tail["more"], tail["rows"]) == (last["cursor"], False, [])


def test_cut_survives_restart(sites):
    """关闭并重新打开网关后，仍可从数据库查到原卷，行中的 detail 是原 JSON 对象。"""
    a, _, database = sites
    a.register(7)
    a.call(cut_url(), {})
    with gateway(database) as recovered:
        response = recovered.call(cut_url())[1]
        assert [row["detail"]["total_stock"] for row in response["rows"]] == [7]


def test_sweep_distinguishes_expired_plan_from_lost_receipt(sites):
    """同次扫描遇到两张到期预留。计划本身已到期的标 expired，仍在有效期的标 blocked 并指出失效票号，审计无缺口。"""
    a, b, _ = sites
    a.register(12)
    first = a.hold("due-first", ttl=2)[1]["reservation_id"]
    second = b.hold("due-second", ttl=3)[1]["reservation_id"]
    assert stage(a, "inspection", 3, [(second, "confirm")], expires=109)[0] == 200
    assert stage(b, "expired-stage", 3, [(first, "cancel")], expires=103)[0] == 200
    assert a.call("/api/reservations/expire", {"now":103})[1]["expired_count"] == 2
    blocked = read_stage(b, "inspection")[2]
    assert (blocked["state"], blocked["confirmation"]["reservation_id"]) == ("blocked", second)
    assert read_stage(a, "expired-stage")[2]["state"] == "expired"
    assert a.call("/reports/staged-audit-gaps/GLOVE") == (200, [])


def test_handover_keeps_ledger_revision_and_units_in_balance(sites):
    """同货号交班的后行已被另一柜台取消，整单须拒绝，结单与结算流水不留下前行。更正原票重办后两本流水能逐笔对上，修订连续、件数守恒。"""
    a, b, _ = sites
    a.register(11)
    ship = a.hold("to-ship", 3)[1]["reservation_id"]
    void = b.hold("to-void", 4)[1]["reservation_id"]
    assert b.end(void,"cancel")[0] == 200
    # The original cashier now submits a second line already settled by the other desk.
    assert sheet(a,"night",4,[(ship,"confirm"),(void,"cancel")])[0] == 409
    assert a.call("/api/ledgers/GLOVE?kind=handover")[1]["rows"] == []
    assert [r["subject"] for r in b.call("/api/ledgers/GLOVE?kind=settlement")[1]["rows"]] == [void]
    assert sheet(a,"night",4,[(ship,"confirm")])[0] == 200
    settlements = b.call("/api/ledgers/GLOVE?kind=settlement")[1]["rows"]
    assert [(row["subject"], row["detail"]["state"]) for row in settlements] == [
        (void,"cancelled"), (ship,"confirmed")
    ]
    for name in ("ledger-booking-gaps", "ledger-balance-continuity", "ledger-units-conservation"):
        assert b.call(f"/reports/{name}/GLOVE") == (200, [])
    feed = b.call("/api/ledgers/GLOVE?kind=handover&limit=1")[1]
    assert [row["subject"] for row in feed["rows"]] == ["night"]
    assert not feed["more"]
    assert b.call("/api/ledgers/GLOVE?kind=handover&after=" + str(feed["cursor"]))[1]["rows"] == []


def test_cut_after_requires_decimal(sites):
    """封卷分页拒绝前导零、小数、超出安全整数的 after，页长不在 1 到 100 也返回 422。原卷仍可正常读取。"""
    a, _, _ = sites
    a.register(4)
    a.call(cut_url(), {})
    assert [a.call(cut_url()+"?after="+n)[0] for n in ("01","0.5","9007199254740992")] == [422]*3
    assert [a.call(cut_url()+f"?limit={n}")[0] for n in (0,101)] == [422,422]
    assert a.call(cut_url())[0] == 200


def test_cut_page_tag_distinguishes_pages(sites):
    """两页的流水内容不同，ETag 也不同。第二页收到第一页标签时仍返回 200 与第二页正文。"""
    a, _, _ = sites
    a.register(8)
    a.hold("today")
    a.call(cut_url(), {})
    _, tag, raw = cut_read(a, cut_url()+"?limit=1")
    at = str(json.loads(raw)["cursor"])
    status, second, wire = cut_read(a, cut_url()+"?limit=1&after="+at, {"If-None-Match":tag})
    assert status == 200 and second != tag and wire


def test_legacy_activity_reprints_replayed_shipment_once(sites):
    """网页交班发出预留，旧柜台重送同单，再从其活动页查回恰好一条 reserved 到 confirmed 的原票记录及原件数。"""
    a, b, _ = sites
    a.register(12)
    rid = a.hold("web-shipment", 3)[1]["reservation_id"]
    original = sheet(a, "outgoing", 2, [(rid, "confirm")])
    assert original[0] == 200
    assert sheet(b, "outgoing", 2, [(rid, "confirm")], counter=True) == original
    legacy = b.call("/counter/v1/activity/GLOVE?rows=5")[1]
    assert legacy["tickets"] == [{"pick": rid, "previous":"reserved", "outcome":"confirmed", "units":3}]


def test_cut_forced_reload_returns_frozen_bytes(sites):
    """另一仓门带同页的弱标签列表返回 304 和空正文。后来过账后用 no-cache 强制重读，即使条件标签是 *，仍返回原卷的完整字节。"""
    a, b, _ = sites
    a.register(8)
    a.call(cut_url(), {})
    original = cut_read(a, cut_url())
    assert cut_read(b, cut_url(), {"If-None-Match":'"past", W/'+original[1]}) == (304, original[1], b"")
    b.hold("after")
    assert cut_read(a, cut_url(), {"If-None-Match":"*", "Cache-Control":"no-cache"}) == original


def test_cut_racing_creators_share_one_receipt(sites):
    """两个站点同时封存同一 SKU、同一分类和卷号，仅一次返回 201，其余返回 200，所有回执相同。"""
    a, b, _ = sites
    a.register(8)
    replies = burst(lambda n: (a,b)[n%2].call(cut_url(), {}), 8)
    assert sorted(s for s,_ in replies) == [200]*7+[201]
    assert all(row == replies[0][1] for _,row in replies)


def test_staged_recovery_preserves_future_plan(sites):
    """同仓有一张已就绪计划和一张生效时刻尚未到的计划。巡检只处理当前可办理的单，未来计划仍为 ready，时间线没有结案。"""
    a, b, _ = sites
    a.register(9)
    now = a.hold("day", 2)[1]["reservation_id"]
    later = b.hold("evening", 3)[1]["reservation_id"]
    assert stage(a, "first", 3, [(now, "confirm")], now=100)[0] == 200
    assert stage(b, "future", 3, [(later, "cancel")], now=180)[0] == 200
    result = a.call("/api/handovers/GLOVE/staged/recover", {"now":104})[1]
    assert [(row["sheet"], row["state"]) for row in result["plans"]] == [("first","applied")]
    assert read_stage(b, "future")[2]["state"] == "ready"
    assert [row["event"] for row in a.call("/api/handovers/GLOVE/staged/future/timeline")[1]] == ["staged"]
