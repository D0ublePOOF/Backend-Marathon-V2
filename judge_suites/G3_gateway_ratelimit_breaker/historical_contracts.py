import concurrent.futures
import hashlib
import json
import random
import time
import pytest
from transport import service
from race import burst


@pytest.fixture(scope="session")
def backend():
    with service(["node", "__hidden_judge__/fixture.cjs"]) as client:
        yield client


@pytest.fixture
def api(backend):
    assert backend("POST", "/control", {"reset": True})[0] == 200
    return backend


def hit(api, path="/proxy/light", who="Desk", status=200, hold=None):
    heads = {"x-api-key": who, "x-customer": who, "x-fixture-code": str(status)}
    if hold:
        heads["x-fixture-ticket"] = hold
    return api("GET", path, headers=heads)[0]


def clock(api, now):
    api("POST", "/control", {"now": now})


def wait_held(api, tag):
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        if tag in api("GET", "/control")[1]["held"]:
            return
    raise AssertionError("upstream admission did not reach the receipt desk")


def test_print_roll_weight(api):
    assert [hit(api, "/proxy/export") for _ in range(3)] == [200, 200, 429]


def test_old_and_current_share_spelling(api):
    for _ in range(2):
        assert hit(api, "/legacy/export", "PrintShop") == 200
    assert hit(api, "/proxy/light", "PrintShop") == 429
    assert hit(api, "/legacy/export", "printshop") == 200
    assert hit(api, "/legacy/export", "printshop") == 200
    assert hit(api, "/legacy/export", "printshop") == 429


def test_seeded_weight_and_reset(api):
    rng = random.Random(343)
    history = []
    receipts = []
    now = 0
    for i in range(160):
        now += rng.randrange(50)
        clock(api, now)
        path, weight = rng.choice([("/proxy/light", 1), ("/proxy/export", 5), ("/proxy/labels", 2)])
        history = [(t, n) for t, n in history if t > now - 1000]
        expected = 429 if sum(n for _, n in history) + weight > 10 else 200
        if expected == 200:
            history.append((now, weight))
        receipts.append((hit(api, path), expected))
    assert all(a == b for a, b in receipts)


def test_exact_retry_time(api):
    hit(api, "/proxy/export")
    clock(api, 120)
    hit(api, "/proxy/export")
    clock(api, 800)
    status, body = api("GET", "/proxy/export", headers={"x-api-key": "Desk"})
    assert (status, body.get("retryAfterMs")) == (429, 200)
    clock(api, 1000)
    assert hit(api, "/proxy/export") == 200


def test_partner_input_rejections(api):
    for code in [500, 404, 503, 400, 400]:
        assert hit(api, status=code) == code
    assert api("GET", "/gateway/status")[1] == {"circuitState": "CLOSED", "failures": 0}


def test_only_one_recovery_docket(api):
    for who in ["A", "B"]:
        hit(api, who=who, status=503)
    clock(api, 50)
    with concurrent.futures.ThreadPoolExecutor(1) as desk:
        pending = desk.submit(hit, api, "/proxy/light", "P", 200, "first")
        try:
            wait_held(api, "first")
            statuses = burst([lambda i=i: hit(api, who=f"next-{i}") for i in range(12)])
        finally:
            api("POST", "/control", {"release": "first"})
        assert pending.result(timeout=2) == 200
    assert statuses == [503] * 12
    assert api("GET", "/gateway/status")[1]["circuitState"] == "HALF_OPEN"


def test_old_receipt_after_trip(api):
    with concurrent.futures.ThreadPoolExecutor(1) as desk:
        pending = desk.submit(hit, api, "/proxy/light", "old", 200, "old")
        try:
            wait_held(api, "old")
            hit(api, who="x", status=500)
            hit(api, who="y", status=503)
        finally:
            api("POST", "/control", {"release": "old"})
        assert pending.result(timeout=2) == 200
    clock(api, 50)
    assert hit(api, who="new") == 200
    assert api("GET", "/gateway/status")[1]["circuitState"] == "HALF_OPEN"
    assert hit(api, who="new2") == 200
    assert api("GET", "/gateway/status")[1]["circuitState"] == "CLOSED"


def test_parallel_client_budgets(api):
    paths = ["/legacy/export", "/proxy/export"] * 6
    replies = burst([lambda route=path: hit(api, route, "Weekend") for path in paths])
    assert (replies.count(200), replies.count(429), api("GET", "/control")[1]["visits"]) == (2, 10, 2)


def test_window_waits_for_enough_distinct_bookings(api):
    """旧柜台先发四份轻查询，稍后再发六份。要容纳五单位导出，第一次过期仍不足，拒单给出等到第二次过期的最短毫秒数，恰好到点可办。"""
    assert batch(api,[("ping",4)],legacy=True,who="shifts")[0] == 207
    clock(api,280)
    assert batch(api,[("light",6)],who="shifts")[0] == 207
    clock(api,900)
    status, body = api("GET","/proxy/export",headers={"x-api-key":"shifts"})
    assert (status,body["retryAfterMs"]) == (429,380)
    clock(api,1000)
    assert hit(api,"/proxy/export","shifts") == 429
    clock(api,1280)
    assert hit(api,"/legacy/export","shifts") == 200


def test_non_server_replies_reset_failure_streak(api):
    assert hit(api, status=500) == 500
    assert api("GET", "/gateway/status")[1] == {"circuitState": "CLOSED", "failures": 1}
    assert hit(api, status=404) == 404
    assert api("GET", "/gateway/status")[1] == {"circuitState": "CLOSED", "failures": 0}
    assert hit(api,status=503) == 503
    assert hit(api,status=400) == 400
    assert api("GET", "/gateway/status")[1] == {"circuitState":"CLOSED","failures":0}


def test_invalid_large_weights_do_not_corrupt_another_customer(api):
    assert hit(api, "/proxy/export", "alpha") == 200
    assert hit(api, "/proxy/export", "alpha") == 200
    assert hit(api, "/proxy/export", "alpha") == 429
    assert hit(api, "/proxy/light", "beta") == 200
    assert hit(api, "/proxy/light", "beta") == 200


def test_mixed_tariff_costs_share_the_exact_boundary(api):
    clock(api, 0)
    assert hit(api, "/proxy/export", "mixed") == 200
    assert hit(api, "/proxy/labels", "mixed") == 200
    assert hit(api, "/proxy/light", "mixed") == 200
    assert hit(api, "/proxy/light", "mixed") == 200
    assert hit(api, "/proxy/light", "mixed") == 200
    assert hit(api, "/proxy/light", "mixed") == 429
    clock(api, 1000)
    assert hit(api, "/proxy/export", "mixed") == 200


def test_invalid_batch_frees_original_customer_budget(api):
    """客户交批件时末行份数为零，整张批件返回 400，后端没有收到早先的有效行。旧柜台改正同一批件后仍有完整十单位额度。"""
    assert batch(api,[("export",1),("light",0)],who="night")[0] == 400
    assert api("GET","/control")[1]["visits"] == 0
    assert batch(api,[("export",2)],legacy=True,who="night")[0] == 207
    assert hit(api,who="night") == 429





def test_bad_upstream_response_is_recorded_as_transport_failure(api):
    status, payload = api('GET', '/proxy/light', headers={'x-fixture-code': '701'})
    assert (status, payload) == (502, {'error': 'UPSTREAM_ERROR'})
    assert hit(api, status=503) == 503
    assert api('GET', '/gateway/status')[1] == {'circuitState': 'OPEN', 'failures': 2}


def test_cold_desks_keep_station_and_customer_separate(api):
    for path, station in [('/proxy/export', 'web'), ('/legacy/export', 'print')]:
        status, payload = api('GET', path, headers={'x-api-key': 'Dock', 'x-customer': 'Dock'})
        assert (status, payload.get('station')) == (200, station)
    assert hit(api, '/proxy/light', 'Dock') == 429
    assert hit(api, '/proxy/light', 'dock') == 200


def test_hung_probe_is_settled_and_its_late_reply_cannot_reopen(api):
    for who in ('one', 'two'):
        assert hit(api, who=who, status=500) == 500
    clock(api, 50)
    with concurrent.futures.ThreadPoolExecutor(1) as executor:
        future = executor.submit(hit, api, '/proxy/light', 'recovery', 200, 'recovery')
        try:
            wait_held(api, 'recovery')
            try:
                response = future.result(timeout=2)
            except concurrent.futures.TimeoutError:
                raise AssertionError('gateway did not settle the pending probe before the deadline') from None
            assert response == 502
            assert api('GET', '/gateway/status')[1] == {'circuitState': 'OPEN', 'failures': 3}
        finally:
            api('POST', '/control', {'release': 'recovery'})
    clock(api, 100)
    assert hit(api, who='new') == 200
    assert hit(api, who='new2') == 200
    assert api('GET', '/gateway/status')[1]['circuitState'] == 'CLOSED'



def test_rejected_print_batch_never_spends_an_earlier_line(api):
    lines = {"items": [{"service": "light", "quantity": 1}, {"service": "export", "quantity": 2}]}
    status, body = api("POST", "/gateway/batches", lines, headers={"x-api-key": "Print"})
    assert (status, body) == (429, {"error": "RATE_LIMITED", "retryAfterMs": 1000})
    assert api("GET", "/control")[1]["visits"] == 0
    assert [hit(api, "/legacy/export", "Print") for _ in range(3)] == [200, 200, 429]


def test_old_print_batch_settles_once_for_multiple_failed_copies(api):
    clock(api, 1767225600000)
    body = {"entries": [{"route": "/legacy/label-roll", "copies": 3}]}
    status, result = api("POST", "/legacy/print-batch", body,
                         headers={"x-customer": "Office", "x-fixture-code": "500"})
    assert status == 207
    assert result == {"entries": [{"route": "labels", "codes": [500, 500, 500]}]}
    assert api("GET", "/gateway/status")[1] == {"circuitState": "CLOSED", "failures": 1}
    assert hit(api, "/proxy/export", "Office") == 429
    assert hit(api, "/proxy/light", "Office", 503) == 503
    assert api("GET", "/gateway/status")[1] == {"circuitState": "OPEN", "failures": 2}

def traffic(api, station="all", buckets=1):
    return api("GET", f"/gateway/traffic?station={station}&buckets={buckets}")[1]["rows"]


def batch(api, rows, code=200, *, legacy=False, who="Roll"):
    if legacy:
        body = {"entries": [{"route": "/legacy/" + route, "copies": n} for route, n in rows]}
        return api("POST", "/legacy/print-batch", body, headers={"x-customer": who, "x-fixture-code": str(code)})
    body = {"items": [{"service": service, "quantity": n} for service, n in rows]}
    return api("POST", "/gateway/batches", body, headers={"x-api-key": who, "x-fixture-code": str(code)})


def counts(row, *names):
    return tuple(row[name] for name in names)


def test_traffic_empty_bins(api):
    """默认班报包含当前桶及之前五个整秒桶，从早到晚排列，每桶宽 1000 ms，空桶各项为 0。"""
    assert [r["start"] for r in traffic(api,buckets=3)] == [-2000,-1000,0]
    clock(api,6421)
    reply = api("GET","/gateway/traffic")[1]
    assert (reply["widthMs"],reply["station"],[r["start"] for r in reply["rows"]]) == (1000,"all",list(range(1000,6001,1000)))
    assert all(not any(v for k,v in r.items() if k!="start") for r in reply["rows"])


def test_edition_digest_commits_current_print_tariffs(api):
    """打印端在签约费率生效日查询 edition 面板。所有分组服务与同日平面价目表一致，按公开字段顺序计算的 UTF-8 SHA-256 与回执相同。"""
    clock(api, 1767225600000)
    book = api("GET", "/legacy/rate-book", headers={"x-customer": "Office"})[1]
    assert next(row for row in book["rates"] if row["service"] == "labels")["units"] == 3
    status, edition = api("GET", "/legacy/rate-book?layout=edition", headers={"x-customer": "Office"})
    assert status == 200
    digest = edition.pop("digest")
    assert edition["businessDay"] == "2026-01-01" and edition["desk"] == "print"
    assert sorted(row["service"] for office in edition["offices"] for row in office["services"]) == sorted(row["service"] for row in book["rates"])
    wire = json.dumps(edition, separators=(",", ":"), ensure_ascii=False).encode()
    assert hashlib.sha256(wire).hexdigest() == digest
    codes=[hit(api,"/legacy/label-roll","Office") for _ in range(4)]
    assert codes == [200,200,200,429]


def test_traffic_bad_bucket(api):
    """buckets 仅接受 1 到 6 的单个数字，0、7 和 01 都返回 400 与 INVALID_REPORT。"""
    assert [api("GET","/gateway/traffic?buckets="+x)[:2] for x in ("0","7","01")] == [(400,{"error":"INVALID_REPORT"})]*3
    for query in ("station=Web","station=web&station=print","buckets=1&buckets=2"):
        assert api("GET","/gateway/traffic?"+query) == (400,{"error":"INVALID_REPORT"})


def test_declined_probe_restarts_full_cooldown(api):
    """到达冷却边界后首张探测票失败，下一站在这次回执后的冷却期内仍不能送件。恰好满一个新冷却期才可重新探测。"""
    for client in ("trip-A","trip-B"):
        assert hit(api,who=client,status=500) == 500
    clock(api,50)
    assert hit(api,who="probe",status=502) == 502
    visits = api("GET","/control")[1]["visits"]
    clock(api,99)
    assert hit(api,who="early") == 503
    assert api("GET","/control")[1]["visits"] == visits
    clock(api,100)
    assert hit(api,who="on-time") == 200
    assert api("GET","/gateway/status")[1]["circuitState"] == "HALF_OPEN"
    assert hit(api,who="second-probe",status=404) == 404
    assert api("GET","/gateway/status")[1] == {"circuitState":"CLOSED","failures":0}


def test_open_rejection_never_consumes_customer_quota(api):
    """冷却拦下客户的重型导出，后端未收到，客户也不被扣五单位。其他客户完成两次健康探测后，原客户仍可按全额打出两份导出。"""
    for client in ("one","two"):
        assert hit(api,who=client,status=500) == 500
    assert hit(api,"/legacy/export","returning") == 503
    assert api("GET","/control")[1]["visits"] == 2
    clock(api,50)
    assert hit(api,who="probe-A") == hit(api,who="probe-B") == 200
    assert [hit(api,"/proxy/export","returning") for _ in range(3)] == [200,200,429]


def test_traffic_admission_uses_actual_tariff(api):
    """网页版单次 export 的班报记 1 次请求、1 次准入、1 份交付以及实际的 5 单位工作量。"""
    hit(api,"/proxy/export")
    assert counts(traffic(api,"web")[0],"requests","admitted","copies","units") == (1,1,1,5)


def test_mixed_print_receipt_keeps_canonical_rows(api):
    """用别名给打印台交两行不同服务，回执按首办顺序返回目录名与每行份数。整批只占一次请求，实际后端访问数等于总份数。"""
    status, receipt = batch(api,[("label-roll",2),("export",1)],legacy=True)
    assert status == 207
    assert receipt["entries"] == [
        {"route":"labels","codes":[200,200]}, {"route":"export","codes":[200]}
    ]
    assert api("GET","/control")[1]["visits"] == 3
    assert hit(api,"/proxy/labels","Roll") == 429
    assert hit(api,"/proxy/light","Roll") == 200


def test_traffic_desk_sums(api):
    """all 逐字段汇合两站点的班报；网页轻查询一份与打印导出一份共计 2 份、6 单位。"""
    hit(api,"/proxy/light")
    assert [traffic(api,s)[0]["requests"] for s in ("web","print")] == [1,0]
    hit(api,"/legacy/export")
    assert counts(traffic(api)[0],"admitted","copies","units") == (2,2,6)
    assert [traffic(api,s)[0]["units"] for s in ("web","print")] == [1,5]


def test_traffic_cutover_boundary(api):
    """第 999 和 1000 毫秒完成的请求分别进入相邻两个桶，已有桶的单位数不被覆盖。"""
    clock(api,999)
    hit(api,"/proxy/light")
    clock(api,1000)
    hit(api,"/proxy/export")
    assert [(r["start"],r["units"]) for r in traffic(api,buckets=2)] == [(0,1),(1000,5)]


def test_traffic_retention(api):
    """业务时钟跨过六个桶后，旧请求不再出现在任何可读桶中。查询班报本身不产生业务记录。"""
    hit(api)
    clock(api,6000)
    assert sum(r["requests"] for r in traffic(api,buckets=6)) == 0
    assert traffic(api)[0]["requests"] == 0


def test_traffic_denied_quota(api):
    """本地 429 只增加 requests 和 limited。相同客户已用完配额时的第三笔拒绝不扣单位、不算交付或后端故障。"""
    for _ in range(3): hit(api,"/proxy/export")
    assert counts(traffic(api)[0],"requests","limited","admitted","copies","units","failures") == (3,1,2,2,10,0)


def test_traffic_upstream_429(api):
    """合作方自己返回的 429 属于一次已准入交付。它既不是本地额度拒绝，也不计后端 5xx。"""
    hit(api,status=429)
    assert counts(traffic(api)[0],"admitted","limited","failures","units") == (1,0,0,1)


def test_traffic_upstream_503(api):
    """用新的客户号各发两笔 503 后熔断开启，第三个请求在本地被退回。班报把两次后端失败和一次本地 open 分开。"""
    for user in ("first","second","third"):
        hit(api,who=user,status=503)
    assert counts(traffic(api)[0],"requests","admitted","failures","open","units") == (3,2,2,1,2)


def test_traffic_healthy_partner_rejection(api):
    """一次 500 后再收到合作方 404，班报保留已经发生的那次失败，熔断状态的连续失败计数归零。"""
    hit(api,status=500)
    hit(api,status=404)
    assert traffic(api)[0]["failures"] == 1
    assert api("GET","/gateway/status")[1]["failures"] == 0


def test_traffic_batch_copies(api):
    """一张含多个服务及份数的批单记一次准入，份数相加，工作量按每行的实际费率乘份数再求和。"""
    assert batch(api,[("light",2),("labels",3)])[0] == 207
    assert counts(traffic(api,"web")[0],"requests","admitted","copies","units") == (1,1,5,8)


def test_traffic_rejected_batch(api):
    """整张批单超过额度时只增加一次 limited，任何一行都不计 copies 或 units。"""
    batch(api,[("export",2),("light",1)])
    assert counts(traffic(api)[0],"requests","limited","copies","units") == (1,1,0,0)


def test_traffic_invalid_batch(api):
    """缺少有效服务的批单返回 400。班报记一次 invalid，准入与失败计数均为零。"""
    batch(api,[("unknown",1)])
    assert counts(traffic(api)[0],"requests","invalid","admitted","failures") == (1,1,0,0)


def test_traffic_failed_batch_once(api):
    """同一获准批次里多份均返回 5xx，班报只计一次失败，并保留实际交付份数。"""
    batch(api,[("light",2),("labels",2)],503)
    assert counts(traffic(api)[0],"failures","admitted","copies","units") == (1,1,4,6)


def test_traffic_print_batch_contract(api):
    """旧打印台对签约客户按当日费率记账。2026-01-01 的 Office 打印两份标签计 6 单位，全部归入 print。"""
    clock(api,1767225600000)
    assert batch(api,[("label-roll",2)],legacy=True,who="Office")[0] == 207
    assert counts(traffic(api,"print")[0],"admitted","copies","units") == (1,2,6)
    assert traffic(api,"web")[0]["units"] == 0


def test_traffic_report_during_delivery(api):
    """已经送往后端、尚未收到最终响应的请求不进入完成班报；交付回执返回后才计入。"""
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        pending = pool.submit(hit,api,"/proxy/light","held",200,"open")
        try:
            wait_held(api,"open")
            assert traffic(api)[0]["requests"] == 0
        finally:
            api("POST","/control",{"release":"open"})
        assert pending.result(timeout=2) == 200
    assert traffic(api)[0]["admitted"] == 1


def test_traffic_response_time_bucket(api):
    """跨秒交付按回执完成时刻入桶。在 900 ms 发出的请求到 1050 ms 才完成，前一桶为空。"""
    clock(api,900)
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        pending = pool.submit(hit,api,"/proxy/light","held",200,"late")
        try:
            wait_held(api,"late")
            clock(api,1050)
        finally:
            api("POST","/control",{"release":"late"})
        assert pending.result(timeout=2) == 200
    assert [r["copies"] for r in traffic(api,buckets=2)] == [0,1]


def test_traffic_ignores_management(api):
    """查询网关状态、费率表、班报及未登记路由不计业务。即使访问与代理同名的路由但 HTTP 方法不对，也不入账。"""
    api("GET","/gateway/status")
    api("GET","/legacy/rate-book")
    assert api("POST","/proxy/light",{},raw_body=True)[0] == 404
    assert traffic(api)[0]["requests"] == 0


def test_traffic_quota_before_breaker(api):
    """同一客户先用尽额度，另一个客户触发熔断。已用尽额度者的下一笔拒绝计入 limited，其他有额度的客户才计入 open。"""
    for _ in range(2): hit(api,"/proxy/export","budget")
    for user in ("bad-a","bad-b"): hit(api,who=user,status=500)
    hit(api,who="budget")
    hit(api,who="empty")
    assert counts(traffic(api)[0],"limited","open","failures","units") == (1,1,2,12)


def test_traffic_timeout_has_one_receipt(api):
    """超过配置时间的请求记一次后端失败。迟到的成功回执不增加任何班报计数。"""
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        pending = pool.submit(hit,api,"/proxy/light","slow",200,"late")
        try:
            wait_held(api,"late")
            try: code = pending.result(timeout=2)
            except concurrent.futures.TimeoutError: raise AssertionError("delivery did not meet the timeout") from None
            assert code == 502
        finally: api("POST","/control",{"release":"late"})
    assert counts(traffic(api)[0],"requests","admitted","failures") == (1,1,1)


def test_traffic_concurrent_quotas(api):
    """同一客户的并发旧端和网页导出共享配额。两笔获准后其余退回，班报的请求数、准入数、额度和拒绝数与实收回执一致。"""
    codes = burst([lambda i=i: hit(api,"/proxy/export" if i%2 else "/legacy/export","parallel") for i in range(8)])
    assert (codes.count(200),codes.count(429)) == (2,6)
    assert counts(traffic(api)[0],"requests","admitted","units","limited") == (8,2,10,6)

def test_traffic_delta_periods(api):
    """GET /gateway/traffic/delta 将连续 2×span 个桶等分为 previous 和 current，span 默认为 1。时间范围含 start、排除 end，delta 逐字段按当前减上期，可为负。"""
    clock(api,3000)
    hit(api,"/proxy/export")
    clock(api,4000)
    hit(api,"/proxy/light")
    status,r=api("GET","/gateway/traffic/delta")
    assert status==200
    assert [(r[x]["start"],r[x]["end"],r[x]["units"]) for x in ("previous","current")]==[(3000,4000,5),(4000,5000,1)]
    assert r["delta"]["units"] == -4


def test_traffic_delta_ratio(api):
    """各期 failureRateBps 是 floor(10000×failures/admitted)，分母仅含获准请求。汇总好各桶的计数后算比率，delta 为两个整数基点值相减。"""
    clock(api,2000)
    hit(api,who="X",status=500)
    clock(api,3200)
    hit(api,who="A")
    hit(api,who="B")
    clock(api,4300)
    hit(api,who="C")
    clock(api,5100)
    hit(api,who="D",status=503)
    status,r=api("GET","/gateway/traffic/delta?span=2")
    assert status==200 and [r[x]["failureRateBps"] for x in ("previous","current","delta")]==[3333,5000,1667]


def test_traffic_delta_empty_side(api):
    """指定 print 或 web 时只比较该入口的数据。上期无获准请求则该期 failureRateBps 和比率之差均为 null，本期仍可给出 0。"""
    clock(api,1000)
    hit(api,"/proxy/light",status=500)
    clock(api,2000)
    hit(api,"/legacy/export",who="other")
    r=api("GET","/gateway/traffic/delta?station=print")[1]
    assert (r["previous"]["admitted"],r["current"]["units"],r["previous"]["failureRateBps"],r["current"]["failureRateBps"],r["delta"]["failureRateBps"])==(0,5,None,0,None)


def test_traffic_delta_bounds(api):
    """比较窗 span 只能为 1 到 3 的单个十进制数字；不允许超出总共六个保留桶或重复传值，错误返回 400 和 INVALID_REPORT。"""
    for q in ("span=0","span=4","span=1&span=2","span=01"):
        assert api("GET","/gateway/traffic/delta?"+q)==(400,{"error":"INVALID_REPORT"})


def test_traffic_delta_atomic_batch(api):
    """班报对比和普通班报读取同一批回执。上期因超额整批被拒，本期一次批单三份都返回 5xx 时，差异只新增一次已准入故障。"""
    clock(api,500)
    batch(api,[("export",3)])
    clock(api,1000)
    batch(api,[("light",3)],code=503)
    r=api("GET","/gateway/traffic/delta")[1]
    assert counts(r["delta"],"admitted","limited","copies","failures")== (1,-1,3,1)
    assert r["current"]["failures"] == traffic(api)[0]["failures"]
