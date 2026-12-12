import json
import sqlite3
import subprocess
import sys

from collection_cases import accepted, amount, calendar, counter, create_account, install


def run_report(path, name):
    completed = subprocess.run(
        [sys.executable, "-B", "tools/report.py", str(path), name],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=4,
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout)


def rows_for(path, name, request):
    tenant = request.node.name + "/A"
    return [
        {key: value for key, value in row.items() if key != "tenant"}
        for row in run_report(path, name)
        if row["tenant"] == tenant
    ]


def setup(desk):
    create_account(desk)
    calendar(desk)
    install(desk)


def test_collection_cashbook(counters, shared_counters, request):
    """collection_cashbook 按租户、首次入账顺序列出回款，保留已撤回款号、原金额和 reversed 的 0/1 标记。"""
    a, b, _ = counters
    setup(a)
    for ticket, minor in (("Z/02", "8"), (" A/01 ", "4"), ("middle", "1")):
        accepted(amount(b, "post", ticket, minor=minor), 201)
    accepted(amount(a, "reverse", "Z/02"), 200)
    assert rows_for(shared_counters[2], "collection_cashbook", request) == [
        dict(plan="collection", payment="Z/02", minor="8", reversed=1),
        dict(plan="collection", payment=" A/01 ", minor="4", reversed=0),
        dict(plan="collection", payment="middle", minor="1", reversed=0),
    ]


def test_collection_due(counters, shared_counters, request):
    """collection_due 从首次制单的冻结明细还原每期当地日期、UTC 秒和约定整分。重印前变更日历不会改动旧计划。"""
    from datetime import datetime, timezone

    a, b, _ = counters
    setup(a)
    calendar(b, day=22, expect="1")
    result = rows_for(shared_counters[2], "collection_due", request)
    expected = []
    for month, minor in ((5, "4"), (6, "9"), (7, "17")):
        date = f"2025-{month:02}-15"
        due = int(datetime(2025, month, 15, 12, tzinfo=timezone.utc).timestamp())
        expected.append(
            dict(plan="collection", invoice="May", period=date[:7], date=date, due=due, minor=minor)
        )
    assert result == expected


def test_collection_coverage(counters, shared_counters, request):
    """collection_coverage 每张发票占一行，撤票后仍列原计划；未登记计划的发票也列出，plan 为 null。按租户、账期、发票号排序。"""
    a, b, _ = counters
    setup(a)
    accepted(counter(b, "void", id="May"), 200)
    accepted(counter(a, "issue", id="May-next", period="2025-05"), 201)
    assert rows_for(shared_counters[2], "collection_coverage", request) == [
        dict(period="2025-05", invoice="May", voided=1, plan="collection", principal="30"),
        dict(period="2025-05", invoice="May-next", voided=0, plan=None, principal="30"),
    ]


def test_collection_void_exposure(counters, shared_counters, request):
    """collection_void_exposure 只列已撤票且仍有未撤回款的计划。unresolved 是这些回款的整分之和，payments 是有效笔数；全部撤回后该计划不再列出。"""
    a, b, _ = counters
    setup(a)
    accepted(amount(a, "post", "wire", minor="8"), 201)
    accepted(amount(b, "post", "cancelled", minor="4"), 201)
    accepted(amount(a, "reverse", "cancelled"), 200)
    accepted(counter(b, "void", id="May"), 200)
    assert rows_for(shared_counters[2], "collection_void_exposure", request) == [
        dict(invoice="May", plan="collection", unresolved="8", payments=1)
    ]
    accepted(amount(b, "reverse", "wire"), 200)
    assert rows_for(shared_counters[2], "collection_void_exposure", request) == []


def test_collection_report_legacy(tmp_path):
    """只读报表可打开尚无催收表的旧库。覆盖清单将原发票列作未登记，其余三张清单为空；查询不会写表或升级数据库。"""
    path = tmp_path / "historical-invoices.sqlite"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE invoice(tenant TEXT, id TEXT, period TEXT, amount INTEGER, voided INTEGER)"
        )
        db.execute("INSERT INTO invoice VALUES('old','0004','2023-01',6,1)")
    before = path.read_bytes()
    assert run_report(path, "collection_coverage") == [
        {
            "tenant": "old",
            "period": "2023-01",
            "invoice": "0004",
            "voided": 1,
            "plan": None,
            "principal": "6",
        }
    ]
    for name in ("collection_cashbook", "collection_due", "collection_void_exposure"):
        assert run_report(path, name) == []
    assert path.read_bytes() == before
