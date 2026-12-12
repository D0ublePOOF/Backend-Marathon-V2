from concurrent.futures import ThreadPoolExecutor
import contextlib
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import random
import subprocess
import sys

import pytest
from race import burst
from transport import service

MAY = "2025-05-15T12:00:00Z"


@pytest.fixture(scope="session", autouse=True)
def register():
    subprocess.run(["node", "tools/build.js"], check=True, timeout=15)


def counter(file, **extra):
    return service(["node", "gateway/server.js"], BILLING_DB=str(file), BILLING_PYTHON=sys.executable, **extra)


@pytest.fixture(scope="module")
def shared_counters(tmp_path_factory):
    file = tmp_path_factory.mktemp('shared_counter_cluster') / 'commerce.db'
    with ExitStack() as first_service, ExitStack() as second_service, ThreadPoolExecutor(max_workers=2) as startup:
        second = startup.submit(second_service.enter_context, counter(file))
        first = first_service.enter_context(counter(file))
        yield first, second.result(timeout=4), file


def rewrite_tenant(payload, namespace):
    if not isinstance(payload, dict):
        return payload
    tenant_fields = {'tenant', 'account', 'namespace'}
    return {key: f'{namespace}/{value}' if key in tenant_fields and isinstance(value,str) else value
            for key,value in payload.items()}


def scoped(desk, namespace):
    def request(method, path, data=None, **settings):
        status, *payload = desk(method, path, rewrite_tenant(data,namespace), **settings)
        if isinstance(payload[0],dict) and isinstance(payload[0].get('tenant'),str):
            payload[0]['tenant'] = payload[0]['tenant'].removeprefix(namespace+'/')
        return (status, *payload)
    return request


@pytest.fixture
def counters(request, shared_counters):
    a,b,file = shared_counters
    name = request.node.name
    @contextlib.contextmanager
    def start():
        with counter(file) as fresh:
            yield scoped(fresh,name)
    return scoped(a,name),scoped(b,name),start


@pytest.fixture
def isolated_counters(tmp_path):
    file = tmp_path / 'commerce.db'
    def start():
        return counter(file)
    with ExitStack() as first_service, ExitStack() as second_service, ThreadPoolExecutor(max_workers=2) as startup:
        second = startup.submit(second_service.enter_context, start())
        first = first_service.enter_context(start())
        yield first, second.result(timeout=4), start


def call(desk, op, tenant="A", **data):
    return desk("POST", "/counter/" + op, dict(tenant=tenant, **data))


def enroll(desk, tenant="A", plan="Field"):
    assert call(desk, "enroll", tenant, plan=plan)[0] == 201


def usage(desk, ident, qty, at=MAY, tenant="A", **extra):
    return call(desk, "usage", tenant, id=ident, qty=qty, at=at, **extra)


def quote(desk, period="2025-05", tenant="A"):
    return call(desk, "quote", tenant, period=period)[1]


def issue(desk, ident, period="2025-05", tenant="A"):
    return call(desk, "issue", tenant, id=ident, period=period)


def tariff(units, a=5, b=10, x=10, y=7, z=4):
    return min(units, a)*x + min(max(0,units-a), b-a)*y + max(0,units-b)*z


def terminal(desk, key, count, when=MAY):
    return desk("POST", "/batch/terminal", dict(account="A", seq=key, when=when, count=count))


def test_meter_ids_survive_tape_replay(counters):
    a, b, reopen = counters
    enroll(a)
    serials = ["9007199254740992", "9007199254740993", "0000042", "42"]
    receipts = [terminal(a, key, 1)[0] for key in serials]
    assert receipts == [201] * 4
    with reopen() as cold:
        assert [usage(cold, key, 1)[0] for key in reversed(serials)] == [200] * 4
        assert usage(cold, serials[0], 2)[0] == 409
        assert quote(cold)["units"] == 4


def test_eastbound_month_roll(counters):
    a, b, _ = counters
    enroll(a)
    usage(a, "end", 3, "2025-06-01T01:35:00+02:00")
    call(b, "plan", plan="Studio")
    usage(b, "next", 2, "2025-05-31T21:00:00-03:00")
    assert [(quote(a, month)["plan"], quote(a, month)["cents"]) for month in ["2025-05","2025-06"]] == [("Field",30),("Studio",40)]


def test_expired_pack_on_reissue(counters):
    a, b, _ = counters
    enroll(a)
    call(a, "pack", id="starter", units=5, until=MAY)
    usage(b, "before", 2, "2025-05-15T11:59:59Z", pack="starter")
    usage(b, "edge", 3, MAY, pack="starter")
    assert (quote(a)["covered"], issue(a, "first")[1]["cents"]) == (2, 30)
    assert usage(a, "edge", 3, MAY, pack="starter")[0] == 200
    assert usage(a, "later", 1)[0] == 409
    assert call(a, "void", id="first")[0] == 200
    assert issue(b, "second")[1]["cents"] == 30


def test_seeded_marginal_invoice(counters):
    a, _, _ = counters
    rng = random.Random(4837)
    for i in range(14):
        tenant = f"office-{i}"
        enroll(a, tenant)
        n = rng.randint(11, 99)
        usage(a, "printed", n, tenant=tenant)
        assert issue(a, "M", tenant=tenant)[1]["cents"] == tariff(n)


def test_monthly_snapshot_survives_plan_switch(counters):
    a, b, reopen = counters
    enroll(a)
    usage(a, "early", 5)
    call(b, "plan", plan="Studio")
    usage(b, "late", 4)
    usage(a, "new", 4, "2025-06-01T00:00:00Z")
    with reopen() as cold:
        assert (quote(cold)["cents"], quote(cold, "2025-06")["cents"]) == (78, 80)


def test_void_uses_historical_receivable(counters):
    a, b, reopen = counters
    enroll(a)
    usage(a, "a", 3)
    assert issue(a, "first")[1]["cents"] == 30
    call(b, "plan", plan="Studio")
    for desk in [b, a, b]:
        assert call(desk, "void", id="first")[0] == 200
    with reopen() as cold:
        book = call(cold, "book")[1]
        assert (book["balance"], [r["cents"] for r in book["postings"]]) == (0, [30, -30])
        assert issue(cold, "first")[0] == 409
        assert issue(cold, "second")[1]["cents"] == 30


def test_live_quote_on_other_terminal(counters):
    a, b, _ = counters
    enroll(a)
    usage(a, "one", 1)
    assert quote(a)["cents"] == 10
    usage(b, "two", 3)
    assert quote(a)["cents"] == 40
    enroll(b, "B", "Studio")
    usage(b, "two", 2, tenant="B")
    assert quote(a, tenant="B")["cents"] == 40


def test_parallel_import_and_api(counters):
    a, b, _ = counters
    enroll(a)
    key = "000000000000000000089"
    replies = burst([lambda: terminal(a, key, 1)[0], lambda: usage(b, key, 1)[0]] * 8)
    assert (replies.count(201), replies.count(200)) == (1, 15)
    assert quote(b)["units"] == 1


def test_late_meter_after_void_with_parallel_receipts(counters):
    a, b, _ = counters
    enroll(a)
    usage(a, "original", 4)
    issue(a, "one")
    call(b, "plan", plan="Studio")
    assert all(code == 200 for code in burst([lambda: call(a, "void", id="one")[0], lambda: call(b, "void", id="one")[0]] * 4))
    assert usage(b, "late", 2)[0] == 201
    replies = burst([lambda: issue(a, "two")[0], lambda: issue(b, "two")[0]] * 4)
    assert sorted(replies) == [200] * 7 + [201]
    assert call(a, "book")[1]["balance"] == tariff(6)


def test_monthly_tape_against_independent_model(counters):
    a, b, reopen = counters
    rng = random.Random(771818)
    enroll(a)
    call(a, "pack", id="w", units=9, until="2025-06-01T00:00:00Z")
    boundary = datetime(2025,6,1,tzinfo=timezone.utc)
    totals, covered, available = {}, {}, 9
    events = []
    for i in range(32):
        absolute = boundary + timedelta(seconds=rng.randrange(-90,91))
        zone = timezone(timedelta(hours=rng.choice([-5, 2, 7, 9])))
        when = absolute.astimezone(zone).isoformat()
        n = rng.randint(1,5)
        month = absolute.strftime("%Y-%m")
        free = min(available, n) if absolute < boundary else 0
        available -= free
        totals[month] = totals.get(month,0) + n
        covered[month] = covered.get(month,0) + free
        key = f"{9260000000000000+i}"
        packet = {"account":"A","seq":key,"when":when,"count":n,"bundle":"w"}
        (a if i % 2 else b)("POST", "/batch/terminal", packet)
        events.append((key, n, when))
    with reopen() as cold:
        for key, n, when in reversed(events):
            assert usage(cold, key, n, when, pack="w")[0] == 200
        for month, units in totals.items():
            row = quote(cold, month)
            assert (row["units"], row["covered"], row["cents"]) == (units, covered[month], tariff(units-covered[month]))


def reading(desk, key, stamp, value, tenant="A", meter="rack", granted=201):
    status, body = call(desk, "reading", tenant, meter=meter, ticket=key, at=stamp, value=value)
    assert status == granted
    if status < 300:
        assert body == {"ticket": key, "meter": meter}
    return status


def test_late_counter_tape_rebalances_frozen_months(counters):
    a, b, reopen = counters
    enroll(a)
    before = "2025-04-30T23:59:59Z"
    edge = "2025-05-01T00:00:01Z"
    after = "2025-05-02T00:00:00Z"
    reading(a, "anchor", before, 9997)
    call(b, "plan", plan="Studio")
    reading(b, "head", after, 5)
    assert quote(a)["units"] == 8
    assert issue(a, "May") == (201, {"id": "May", "cents": 128})
    # Splitting a closed month's historical charge preserves its aggregate.
    reading(b, "middle", edge, 9999)
    reading(a, "amend", edge, 0)
    reading(b, "middle", "2025-04-30T20:00:01-04:00", 9999, granted=200)
    reading(b, "amend", edge, 2, granted=409)
    reading(b, "middle", edge, 9999, meter="other", granted=409)
    assert call(a, "book")[1]["balance"] == 128
    # This correction crosses the billed month and changes May's actual units.
    reading(a, "backdated", before, 9995, granted=409)
    assert quote(b)["units"] == 8 and quote(b, "2025-04")["units"] == 0
    call(b, "void", id="May")
    with reopen() as cold:
        # A refused ticket was never claimed and may be submitted unchanged.
        reading(cold, "backdated", before, 9995)
        assert quote(a)["units"] == 10 and quote(a)["plan"] == "Studio"
        assert issue(cold, "May2")[1]["cents"] == 143
        assert call(cold, "book")[1]["balance"] == 143


def test_seeded_concurrent_meter_corrections(counters):
    a, b, reopen = counters
    enroll(a)
    rng = random.Random(991401)
    start = datetime(2025, 5, 31, 23, 59, 40, tzinfo=timezone.utc)
    observations = {}
    arrivals = list(range(36))
    rng.shuffle(arrivals)
    for i in arrivals:
        value = (9967 + 3 * i) % 10000
        observations[i] = value
        zone = timezone(timedelta(hours=rng.choice([-7, 4, 6, 9])))
        local = (start + timedelta(seconds=i)).astimezone(zone).isoformat()
        reading(b if i % 2 else a, str(i), local, value)
    # Two tills can replay the same correction. The first receipt survives a restart.
    correction = (start + timedelta(seconds=22)).isoformat()
    statuses = burst([lambda station=station: call(station, "reading", meter="rack", ticket="field-slip",
          at=correction, value=9910)[0] for station in [a,b]*5])
    assert sorted(statuses) == [200]*9 + [201]
    observations[22] = 9910
    expected = {"2025-05":0, "2025-06":0}
    previous = observations[0]
    for i in sorted(observations)[1:]:
        month = (start + timedelta(seconds=i)).strftime("%Y-%m")
        current = observations[i]
        expected[month] += (current-previous) % 10000
        previous = current
    with reopen() as cold:
        for month, units in expected.items():
            row = quote(cold, month)
            assert (row["units"], row["covered"], row["cents"]) == (units, 0, tariff(units))
            assert issue(b, "statement-"+month, period=month)[1]["cents"] == tariff(units)
        reading(cold, "field-slip", correction, 9910, granted=200)

MAINTENANCE = {
    'v1': {'tenant':'account','period':'month','ticket':'folio','expect':'observed','id':'invoice','replacement':'reprint'},
    'v2': {'tenant':'namespace','period':'cycle','ticket':'job','expect':'cursor','id':'cancelled','replacement':'new_id'},
    'v3': {},
}


def maintain(desk, operation='review', version='v3', tenant='A', period='2025-05', **fields):
    aliases = MAINTENANCE[version]
    packet = {aliases.get(key,key): value for key, value in dict(tenant=tenant, period=period, **fields).items()}
    return desk('POST', f'/maintenance/{version}/{operation}', packet)



def test_historical_terms_survive_catalog_replacement_and_wide_money(counters):
    import json
    from pathlib import Path

    a, b, reopen = counters
    enroll(a)
    assert usage(a, 'late-shift', 4)[0] == 201
    assert issue(a, 'old-ticket')[1]['cents'] == 40
    plan = Path('plans/Field.json')
    original = plan.read_bytes()
    changed = json.loads(original)
    changed['rates'] = [9007199254740993, 7, 4]
    try:
        plan.write_text(json.dumps(changed), encoding='utf-8')
        assert usage(b, 'first-june', 1, '2025-06-01T00:00:00Z')[0] == 201
        with reopen() as cold:
            assert quote(cold)['cents'] == 40
            assert issue(cold, 'large', '2025-06')[1]['cents'] == '9007199254740993'
            assert maintain(cold, period='2025-06')[1]['cents'] == '9007199254740993'
            status, new = maintain(cold, 'reopen', ticket='A/9', expect='2', id='old-ticket', replacement='reprint')
            assert (status, new['cents']) == (201, '40')
            assert call(cold, 'book')[1]['balance'] == '9007199254741033'
    finally:
        plan.write_bytes(original)


NIGHT_ALIASES = {
    'v1': dict(tenant='account', run='sheet', steps='jobs', owner='desk', now='epoch', lease='hold', fence='claim'),
    'v2': dict(tenant='namespace', run='batch', steps='commands', owner='steward', now='clock', lease='seconds', fence='generation'),
    'v3': {},
}


def night(desk, operation, version='v3', tenant='A', run='07', **fields):
    aliases = NIGHT_ALIASES[version]
    step_aliases = MAINTENANCE[version]
    if 'steps' in fields:
        fields['steps'] = [{step_aliases.get(key,key): value for key,value in step.items()} for step in fields['steps']]
    packet = {aliases.get(key,key): value for key,value in dict(tenant=tenant,run=run,**fields).items()}
    return desk('POST', f'/night/{version}/{operation}', packet)



SEAL_ALIASES = {
    'v1': dict(tenant='account', period='month', seal='certificate', expect='observed', invoice='bill'),
    'v2': dict(tenant='namespace', period='cycle', seal='edition', expect='cursor', invoice='document'),
    'v3': {},
}


def receipt(desk, op, seal, version='v3', period='2025-05', _tag=None, **values):
    aliases = SEAL_ALIASES[version]
    data = {aliases.get(key,key): value for key,value in dict(tenant='A', period=period, seal=seal, **values).items()}
    headers = {'If-None-Match': _tag} if _tag is not None else None
    return desk('POST', f'/seals/{version}/{op}', data, headers=headers, metadata=True)



def prove_worker_reconnect(tmp_path):
    wrapper, marker = tmp_path / 'counter_shift.py', tmp_path / 'counter_shift.closed'
    wrapper.write_text(
        'import os, runpy, sys\nfrom pathlib import Path\n'
        'marker = Path(os.environ["BILLING_SHIFT_MARKER"])\n'
        'if not marker.exists():\n'
        '    sys.stdin.readline()\n    marker.touch()\n    sys.exit(9)\n'
        'worker = Path("hub/worker.py").resolve()\n'
        'sys.path.insert(0, str(worker.parent))\nrunpy.run_path(str(worker), run_name="__main__")\n',
        encoding='utf-8',
    )
    with service(['node', 'gateway/server.js'], BILLING_DB=str(tmp_path / 'commerce.db'), BILLING_PYTHON=sys.executable,
                 BILLING_WORKER_ENTRY=str(wrapper), BILLING_SHIFT_MARKER=str(marker)) as restarted:
        assert receipt(restarted, 'fetch', 'reprint')[0] == 503
        assert receipt(restarted, 'fetch', 'reprint')[0] == 200




from historical import install_archive, reply_tuples
import base64
import hashlib
import sqlite3


@pytest.fixture(scope="module")
def archived_counters(tmp_path_factory):
    folder = tmp_path_factory.mktemp("archived_counter_cluster")
    def reopen():
        return counter(folder / "commerce.db")
    with reopen() as a, reopen() as b:
        # The gateway opens its SQLite worker on the first request.
        call(a, "book", "archive-bootstrap")
        yield a, b, reopen, folder


def calendar_command(desk, version, operation, request):
    return desk("POST", f"/calendar/{version}/{operation}", request)


def test_review_late_meter_rollup(archived_counters):
    '两台表跨月从 9997 回卷和正常增长，旧版月结恢复 13 个单位、97 分，修订升一次并记录原计数和实计数。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_review_late_meter_rollup")
    assert maintain(b, version='v1', tenant="rebuild")[1]['revision'] == '2'
    status, answer = maintain(b, 'reconcile', 'v1', ticket='9007199254740993', expect='2', tenant="rebuild")
    assert (status, answer['cents'], answer['metered'], answer['revision']) == (201, '97', 13, '3')
    assert answer['reviews'] == [dict(revision=3, ticket='9007199254740993', prior_units=13, actual_units=13)]


def test_review_receipt_after_restart(archived_counters):
    '重启后用旧修订重提交同一大号结算票得到原结果；改月份报 review_conflict，相邻的大整数票号仍可另行入账。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_review_receipt_after_restart")
    answer = given["answer"]
    with reopen() as cold:
        assert maintain(cold, 'reconcile', 'v2', ticket='9007199254740993', expect='0', tenant="rebuild") == (200, answer)
        assert maintain(cold, 'reconcile', ticket='9007199254740993', expect='3', period='2025-06', tenant="rebuild") == (409, {'error':'review_conflict'})
        assert maintain(cold, 'reconcile', 'v2', ticket='9007199254740992', expect='3', tenant="rebuild")[0] == 201
    assert len(maintain(a, tenant="rebuild")[1]['reviews']) == 2


def test_review_rejected_ticket_reusable(archived_counters):
    '月结首次提交带未来修订返回 review_stale，改成当前修订仍能使用同一票号成功。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_review_rejected_ticket_reusable")
    assert maintain(a)[1]['revision'] == '1'
    assert maintain(b, 'reconcile', ticket='future', expect='2') == (409, {'error':'review_stale'})
    assert maintain(b, 'reconcile', ticket='future', expect='1')[0] == 201


def test_review_concurrent_retry(archived_counters):
    '两柜台并发使用同一月结票，只有一个 201，其余回原结果；该月审计仅一条新增，另一月份的修订不变。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_review_concurrent_retry")
    results = burst([lambda desk=desk: maintain(desk, 'reconcile', ticket='000012', expect='2')
                     for desk in [a,b]*4])
    assert sorted(status for status, _ in results) == [200]*7 + [201]
    assert len({str(reply) for _, reply in results}) == 1
    assert [row['ticket'] for row in maintain(b)[1]['reviews']] == ['future', '000012']
    assert maintain(a, period='2025-06')[1]['revision'] == '1'


def test_invoice_replacement_rollback(archived_counters):
    '重打原发票时遇到别月已占用的新号，两侧都保持原发票有效，该月继续拒收普通补记。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_invoice_replacement_rollback")
    assert maintain(b, 'reopen', ticket='0009', expect='2', id='old-paper', replacement='allocated')[0] == 409
    assert issue(b, 'old-paper')[0] == 200
    assert usage(a, 'missed', 1)[0] == 409


def test_invoice_replace_two_counters(archived_counters):
    '两个柜台并发以同票换开发票，只有一个 201；重启后账本只出现一次冲销和新单，跨月总额一致。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_invoice_replace_two_counters")
    replies = burst([lambda desk=desk: maintain(desk, 'reopen', 'v2', ticket='0009', expect='2',
                     id='old-paper', replacement='reprinted') for desk in [a,b]*3])
    assert sorted(status for status, _ in replies) == [200]*5 + [201]
    assert all(reply == dict(id='reprinted', cents='30', ticket='0009', revision='4') for _, reply in replies)
    with reopen() as cold:
        bill = call(cold, 'book')[1]
        assert bill['balance'] == 70
        assert [r['cents'] for r in bill['postings']] == [30,40,-30,30]


def test_review_preserves_posted_quote(archived_counters):
    '已出票的月份按回卷表重新核算，返回原月 11 个单位和 89 分，另一柜台查询的已开价格保持不变。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_review_preserves_posted_quote")
    status, reply = maintain(b, 'reconcile', 'v2', ticket='01', expect='3')
    assert (status, reply['metered'], reply['cents']) == (201, 11, '89')
    assert quote(a)['cents'] == 89


def test_review_closed_month_late_reading(archived_counters):
    '已结算的月份补录更早的表读数后修订递增，旧修订结算被拒绝，已过账余额保持原值。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_review_closed_month_late_reading")
    assert reading(b, 'late', '2025-05-01T00:00:00Z', 0) == 201
    assert maintain(a)[1]['revision'] == '5'
    assert maintain(b, 'reconcile', ticket='02', expect='4') == (409, {'error':'review_stale'})
    assert call(b, 'book')[1]['balance'] == 89


def test_review_repairs_imported_rollup(archived_counters):
    '历史导入把月汇总改为 1，但原始读数仍可核对。重新结算应按读数恢复 40 分，另一柜台报价一致。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_review_repairs_imported_rollup")
    with sqlite3.connect(tmp_path / "commerce.db") as connection:
        connection.execute('UPDATE meter_rollup SET units=1 WHERE tenant=? AND period=?', ('archive','2025-05'))
    status, reply = maintain(b, 'reconcile', ticket='paper-patch', expect='1', tenant="archive")
    assert (status, reply.get('cents')) == (201, '40')
    assert quote(a, tenant="archive")['cents'] == 40


def test_invoice_uses_terms_after_repair(archived_counters):
    '原月份已修复且费率已冻结，随后套餐换成 Studio，再开五月发票仍记原来的 40 分。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_invoice_uses_terms_after_repair")
    assert call(a, 'plan', plan='Studio', tenant="archive")[0] == 200
    assert issue(b, 'after-nightly', tenant="archive")[1]['cents'] == 40


def test_night_submit_versions(archived_counters):
    '旧柜台提交两个月的夜班，桌面柜台查询得到原始班次号和 pending 状态。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_night_submit_versions")
    steps = [dict(period='2025-05',ticket='0/A',expect='1'),dict(period='2025-06',ticket='0/B',expect='1')]
    assert night(a,'submit','v1',steps=steps)[0] == 201
    status, summary = night(b,'show','v2')
    assert (status, summary.get('run'), summary.get('state')) == (200, '07', 'pending')


def test_night_receipt_step_order(archived_counters):
    '同班次用桌面字段重交会复用回执，把两个月的步骤调换则返回 night_conflict。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_night_receipt_step_order")
    steps = given["steps"]
    assert night(b,'submit','v2',steps=list(reversed(steps))) == (409,{'error':'night_conflict'})
    assert night(b,'submit','v2',steps=steps)[0] == 200


def test_night_one_tick_one_month(archived_counters):
    '领取两步夜班后只执行一次 tick，只有第一月完成，班次仍是 running，第二月保持 pending。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_night_one_tick_one_month")
    assert night(a,'claim','v3',owner='desk',now=100,lease=2)[1]['fence'] == '1'
    code, current = night(a,'tick',owner='desk',now=101,fence='1')
    assert (code, current['state'], [step['state'] for step in current['steps']]) == (200,'running',['done','pending'])


def test_night_restart_fences_same_owner(archived_counters):
    '同名接班人在租约边界从新进程接手，旧围栏不能继续；新围栏只办剩余月份，两个月的金额正确，首月不重复。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_night_restart_fences_same_owner")
    with reopen() as cold:
        assert night(cold,'claim','v2',owner='desk',now=102,lease=2)[1]['fence'] == '2'
        assert night(a,'tick',owner='desk',now=102,fence='1') == (409,{'error':'night_fence'})
        code, done = night(cold,'tick','v2',owner='desk',now=102,fence='2')
        assert (code, done['state'], [step['answer']['cents'] for step in done['steps']]) == (200,'done',['71','57'])
    assert [line['ticket'] for line in maintain(a)[1]['reviews']] == ['0/A']


def test_night_stale_middle_stops_following(archived_counters):
    '首月已完成时插入六月补记，夜班第二步报 review_stale 并停住，七月仍待办且没有夜间审计。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_night_stale_middle_stops_following")
    assert usage(b, 'late-june', 1, '2025-06-10T00:00:00Z')[0] == 201
    status, progress = night(a,'tick',owner='night',now=11,fence='1')
    assert (status, progress['state']) == (200,'blocked')
    assert [step['state'] for step in progress['steps']] == ['done','blocked','pending']
    assert progress['steps'][1]['answer'] == {'error':'review_stale'}
    assert maintain(b,period='2025-07')[1]['reviews'] == []


def test_night_blocked_is_terminal(archived_counters):
    '修订冲突导致班次已 blocked，即使原租约已到期，另一位人员再认领仍然收到 night_finished。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_night_blocked_is_terminal")
    assert night(a,'claim',owner='shift2',now=21,lease=12) == (409,{'error':'night_finished'})


def test_seal_checks_invoice_and_revision(archived_counters):
    '封存前分别校验月份修订和实际发票，旧修订拒绝，拿另一月份的活跃发票返回 seal_invoice。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_seal_checks_invoice_and_revision")
    assert receipt(a, 'post', 'archive', 'v1', expect='1', invoice='old-paper')[0] == 409
    assert receipt(a, 'post', 'archive', 'v2', expect='2', invoice='allocated')[1] == {'error':'seal_invoice'}


def test_seal_bytes_and_validator(archived_counters):
    '封存当月活跃发票时记录原账额、用量、套餐和过账行；HTTP ETag 按原始响应字节长度和 SHA-256 生成。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_seal_bytes_and_validator")
    code, evidence, headers, body = receipt(a, 'post', 'archive', 'v3', expect='2', invoice='old-paper')
    expected = dict(period='2025-05', seal='archive', invoice='old-paper', revision='2', balance='30', cents='30',
                    units=3, covered=0, plan='Field', postings=[dict(invoice='old-paper', kind='issue', cents='30')])
    assert (code,evidence) == (201,expected)
    chars = '0123456789abcdefghijklmnopqrstuv'
    n, width = len(body), ''
    while n:
        n, digit = divmod(n, 32)
        width = chars[digit] + width
    digest = base64.urlsafe_b64encode(hashlib.sha256(body).digest()).rstrip(b'=').decode()
    tag = f'"{width}~{digest}"'
    assert headers['ETag'] == tag


def test_seal_conditional_fetch_and_replay(archived_counters):
    '另一代柜台用弱 ETag 读取已封账单得到 304；同张封单即使带旧修订和通配条件，重交仍返回首次正文。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_seal_conditional_fetch_and_replay")
    expected = given["expected"]
    tag = given["tag"]
    assert receipt(b, 'fetch', 'archive', 'v2', _tag='W/'+tag)[:2] == (304, None)
    assert receipt(b, 'post', 'archive', 'v1', expect='0', invoice='old-paper', _tag='*')[:2] == (200, expected)


def test_seal_tenant_id_and_month(archived_counters):
    '同个封号按别月查询为 404，重用该号封别月则冲突，另用新号封别月可成功且 ETag 不同。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_seal_tenant_id_and_month")
    tag = given["tag"]
    assert receipt(a, 'fetch', 'archive', 'v1', '2025-06')[:2] == (404, {'error':'seal'})
    assert receipt(a, 'post', 'archive', 'v1', '2025-06', expect='2', invoice='allocated')[:2] == (409, {'error':'seal_conflict'})
    code, _, second_headers, _ = receipt(a, 'post', 'archive-june', 'v1', '2025-06', expect='2', invoice='allocated')
    assert code == 201 and second_headers['ETag'] != tag


def test_seal_postings_after_reissue(archived_counters):
    '换开发票不改变旧封单。新封单列原票、冲销和新票三笔，按新封单的 ETag 查询得到 304。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_seal_postings_after_reissue")
    assert receipt(a, 'fetch', 'archive', 'v1')[1]['invoice'] == 'old-paper'
    code, snapshot, second_headers, _ = receipt(b, 'post', 'reprint', 'v3', expect='4', invoice='reprinted')
    assert code == 201
    assert [(row['kind'], row['cents']) for row in snapshot['postings']] == [('issue','30'),('void','-30'),('issue','30')]
    assert receipt(a, 'fetch', 'reprint', 'v3', _tag=second_headers['ETag'])[:2] == (304, None)


def test_seal_refuses_unbalanced_ledger(archived_counters):
    '历史冲销凭证差一分时，不能按它出新封单；已冻结的账单仍可原样读取。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_seal_refuses_unbalanced_ledger")
    snapshot = given["snapshot"]
    with sqlite3.connect(tmp_path / 'commerce.db') as conn:
        conn.execute("UPDATE posting SET cents=-29 WHERE tenant='A' AND invoice='old-paper' AND kind='void'")
    assert receipt(a, 'post', 'adjusted', 'v3', expect='4', invoice='reprinted')[:2] == (409, {'error':'seal_evidence'})
    assert receipt(b, 'fetch', 'reprint', 'v2')[1] == snapshot


def test_worker_dies_between_requests(archived_counters):
    '本地账务工人读到请求后退出，首次取封单返回 503，下一次重连后从同一账本读回原封单。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_worker_dies_between_requests")
    prove_worker_reconnect(tmp_path)


def test_calendar_local_month_length(archived_counters):
    '用正半小时时区把每月 31 日设为结算日，跨 2038 年二月及小月时按当地月末和指定钟点换算到准确 UTC 秒。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_calendar_local_month_length")
    calendar = calendar_command
    historical = dict(account='A',book='eastern-ledger',first='2038-01',months=4,utc_minutes=330,
                      cut_day=31,cut_hour=1,observed='0')
    status, snapshot = calendar(a, 'v1', 'save', historical)
    tz = timezone(timedelta(minutes=330))
    expected = [(date.strftime('%Y-%m'), int(date.timestamp())) for date in (
        datetime(2038,1,31,1,tzinfo=tz), datetime(2038,2,28,1,tzinfo=tz),
        datetime(2038,3,31,1,tzinfo=tz), datetime(2038,4,30,1,tzinfo=tz),
    )]
    assert status == 201
    assert [(item['period'],item['due']) for item in snapshot['months']] == expected


def test_calendar_historical_versions(archived_counters):
    '桌面柜台按旧号可读原日历；旧修订修改应拒绝，发布新时区的新版本后仍能取回原版全部月份。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_calendar_historical_versions")
    historical = given["historical"]
    snapshot = given["snapshot"]
    calendar = calendar_command
    assert calendar(b, 'v2', 'show', dict(namespace='A',calendar='eastern-ledger',version='1')) == (200,snapshot)
    assert calendar(b, 'v1', 'save', historical) == (409,{'error':'calendar_stale'})
    assert calendar(b, 'v3', 'save', dict(tenant='A',schedule='eastern-ledger',start='2040-02',count=1,
                 offset=-420,day=31,hour=19,expect='1'))[1]['revision'] == '2'
    assert calendar(a, 'v3', 'show', dict(tenant='A',schedule='eastern-ledger',target='1')) == (200,snapshot)


def test_manifest_invalid_certificate_atomic(archived_counters):
    '旧版 YAML 交班里第一张证书有效、第二张缺失或属于别月，两种都整份拒绝，未占用第一月份。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_manifest_invalid_certificate_atomic")
    path = '/handoff/v1/import'
    decline = "account: A\nlist: 000745\ncalendar: shop-months\nedition: 1\nbills:\n  - month: 2025-05\n    certificate: archive\n  - month: 2025-06\n    certificate: absent\n"
    wrong_period = decline.replace('certificate: absent','certificate: reprint')
    assert a('POST',path,{'document':decline}) == (409,{'error':'certificate'})
    assert b('POST',path,{'document':wrong_period}) == (409,{'error':'certificate'})

    assert b("POST","/handoff/v3/export",{"tenant":"A","manifest":"000745"}) == (404,{"error":"manifest"})
    valid = decline.replace("certificate: absent","certificate: archive-june")
    assert a("POST",path,{"document":valid})[0] == 201


def test_manifest_pins_calendar_version(archived_counters):
    'YAML 的交班日历已升版，按文件指明的第一版冻结各月证书、原顺序和原始到期秒，保留交班号前导零。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_manifest_pins_calendar_version")
    decline = given["decline"]
    path = given["path"]
    stamp = lambda year,month,day: int(datetime(year,month,day,12,tzinfo=timezone.utc).timestamp())
    full = decline.replace('certificate: absent','certificate: archive-june')
    code, finalized = b('POST',path,{'document':full})
    expected = dict(manifest='000745',schedule='shop-months',revision='1',items=[
        dict(period='2025-05',seal='archive',position=0,due=stamp(2025,5,31)),
        dict(period='2025-06',seal='archive-june',position=1,due=stamp(2025,6,30)),
    ])
    assert (code,finalized) == (201,expected)


def test_manifest_cross_format_replay(archived_counters):
    'YAML 已归档的交班再按新版结构化字段提交，得到原来那份交班和原顺序。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_manifest_cross_format_replay")
    expected = given["expected"]
    native = dict(tenant='A',manifest='000745',schedule='shop-months',revision='1',items=[
        dict(period='2025-05',seal='archive'),dict(period='2025-06',seal='archive-june')])
    assert a('POST','/handoff/v3/import',native) == (200,expected)


def test_manifest_owns_months_and_order(archived_counters):
    '换交班号抢占已交接月份返回 period_released；同交班号颠倒月份返回 manifest_conflict。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_manifest_owns_months_and_order")
    native = given["native"]
    assert a('POST','/handoff/v3/import',{**native,'manifest':'competing'}) == (409,{'error':'period_released'})
    assert b('POST','/handoff/v3/import',{**native,'items':list(reversed(native['items']))}) == (409,{'error':'manifest_conflict'})


def test_manifest_export_formats(archived_counters):
    '桌面字段可完整导出历史交班，旧文本格式导出仍保留有前导零的交班单号。'
    a, b, reopen, tmp_path = archived_counters
    given = install_archive(tmp_path / "commerce.db", "test_manifest_export_formats")
    expected = given["expected"]
    assert b('POST','/handoff/v2/export',dict(namespace='A',handover='000745')) == (200,expected)
    code, result = a('POST','/handoff/v3/export',dict(tenant='A',manifest='000745',format='yaml'))
    assert code == 200 and '000745' in result['document']


def test_night_active_owner_exclusive(archived_counters):
    '租约尚有一秒时，第二个柜台领取返回 night_busy，冒用原围栏执行也返回 night_fence，第一月仍待处理。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_night_active_owner_exclusive")
    assert night(b, 'claim', owner='relief', now=101, lease=2) == (409, {'error':'night_busy'})
    assert night(b, 'tick', owner='relief', now=101, fence='1') == (409, {'error':'night_fence'})
    assert [step['state'] for step in night(a, 'show')[1]['steps']] == ['pending', 'pending']


def test_calendar_competing_writers(archived_counters):
    '同名日历已是第一版，两个柜台按版本 1 同时保存不同截止日，只有一个升到第二版，另一个返回 calendar_stale，第一版可重读。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_calendar_competing_writers")
    source = dict(tenant='A', schedule='eastern-ledger', start='2040-02', count=1, offset=0, hour=12, expect='1')
    results = burst([lambda desk=desk, day=day: desk('POST', '/calendar/v3/save', {**source, 'day':day})
                     for desk, day in [(a, 11), (b, 22)]])
    assert sorted(code for code, _ in results) == [201, 409]
    assert next(doc for code, doc in results if code == 409) == {'error':'calendar_stale'}
    second = next(doc for code, doc in results if code == 201)
    key = dict(tenant='A', schedule='eastern-ledger')
    assert second['revision'] == '2'
    assert b('POST', '/calendar/v3/show', key) == (200, second)
    assert a('POST', '/calendar/v3/show', {**key, 'target':'1'})[1]['revision'] == '1'


def test_calendar_history_is_tenant_scoped(archived_counters):
    '另一个租户查同名日历的具体版本应为 404，原租户查不存在的版次也为 404，能按旧字段读取自己的第一版。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_calendar_history_is_tenant_scoped")
    enroll(b, 'Other')
    key = dict(namespace='Other', calendar='eastern-ledger', version='1')
    assert b('POST', '/calendar/v2/show', key) == (404, {'error':'schedule'})
    assert b('POST', '/calendar/v2/show', {**key, 'namespace':'A', 'version':'7'}) == (404, {'error':'schedule'})
    assert a('POST', '/calendar/v2/show', {**key, 'namespace':'A'})[1]['revision'] == '1'


def test_seal_conditional_is_tenant_scoped(archived_counters):
    '用其他租户的账号和通配条件读取同封号返回 404；合法租户用不匹配的条件头取到完整正文，用通配条件取到 304 并保留原 ETag。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_seal_conditional_is_tenant_scoped")
    enroll(b, 'Other')
    foreign = dict(tenant='Other', period='2025-05', seal='archive')
    assert b('POST', '/seals/v3/fetch', foreign, headers={'If-None-Match':'*'})[:2] == (404, {'error':'seal'})
    code, original, meta, raw = receipt(a, 'fetch', 'archive', _tag='"other-content"')
    assert code == 200 and raw and original['invoice'] == 'old-paper'
    code, doc, matched, raw = receipt(b, 'fetch', 'archive', _tag='*')
    assert (code, doc, raw, matched['ETag']) == (304, None, b'', meta['ETag'])


def test_worker_loses_commit_response(archived_counters):
    '账房完成结算却在回送前断开，首次 HTTP 回 503；客户端换柜台重交原票拿到 200，账本只有一条结算记录。'
    a, b, reopen, tmp_path = archived_counters
    install_archive(tmp_path / "commerce.db", "test_worker_loses_commit_response")
    worker = tmp_path / 'response_interrupted.py'
    worker.write_text(
        'import os, subprocess, sys\n'
        'line = sys.stdin.buffer.readline()\n'
        'worker = subprocess.Popen([sys.executable, "-B", "hub/worker.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)\n'
        'worker.stdin.write(line)\nworker.stdin.flush()\n'
        'worker.stdout.readline()\nworker.stdin.close()\nworker.wait(timeout=2)\n',
        encoding='utf-8',
    )
    with counter(tmp_path/'commerce.db', BILLING_WORKER_ENTRY=str(worker)) as interrupted:
        assert maintain(interrupted, 'reconcile', ticket='lost-reply', expect='1')[0] == 503
    code, replay = maintain(b, 'reconcile', ticket='lost-reply', expect='1')
    assert code == 200 and replay['revision'] == '2'
    assert [row['ticket'] for row in maintain(a)[1]['reviews']] == ['lost-reply']


from collection_cases import CASES as COLLECTION_CASES, create_account as open_collection_account, calendar as make_collection_calendar


@pytest.fixture(scope="module")
def collection_archive(shared_counters):
    desk = scoped(shared_counters[0], "collections-reference")
    open_collection_account(desk)
    make_collection_calendar(desk)
    return desk


@pytest.mark.parametrize("case", [run for _, _, run in COLLECTION_CASES], ids=[key for key, _, _ in COLLECTION_CASES])
def test_collection_rules(case, counters, collection_archive):
    case(counters, collection_archive)

from collection_reports import (
    test_collection_cashbook,
    test_collection_coverage,
    test_collection_due,
    test_collection_report_legacy,
    test_collection_void_exposure,
)
