"""Published counter handovers and assertions on HTTP receipts for the recall desk."""
import json
import sqlite3
from contextlib import closing

from origin_quality_cases import mix, receipt, row


BOOK = "航次七"
STATEMENT = "赔款对账"
PACKET = "营业底卷"
VOUCHER = "赔款-40"
LOT_A = ("E", "箱甲")
LOT_B = ("W", "箱乙")
RAW = ("E", "来源")
CLEAR = ("W", "清白")
FIRST = "首件"


def describe(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def differ(action, stage, public_path, expected, actual):
    # The formal runner instruments this comparison and allows only published path names out.
    # JSON true and the number 1 compare equal in Python, so expose the type disagreement.
    if actual == expected and type(actual) is not type(expected):
        actual, expected = False, True
    assert actual == expected, f"{action} | {stage} | {public_path!r} expected={expected!r} actual={actual!r}"


def fields(action, stage, path, actual, expected, exact=False):
    """Compare the scored public fields; list order and JSON scalar types are significant."""
    if type(actual) is not type(expected):
        differ(action, stage, path, expected, actual)
    if isinstance(expected, dict):
        for name, value in expected.items():
            if name not in actual:
                received = {key: actual[key] for key in expected if key in actual}
                differ(action, stage, path, expected, received)
            fields(action, stage, (*path, name), actual[name], value, exact)
        if exact and actual.keys() != expected.keys():
            differ(action, stage, path, expected, actual)
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            differ(action, stage, path, len(expected), len(actual))
        for i, value in enumerate(expected):
            fields(action, stage, (*path, i), actual[i], value, exact)
    elif actual != expected:
        differ(action, stage, path, expected, actual)


def wrong_status(action, stage, received, expected, status):
    # The runner already accepts several named comparison failures for one scored check.
    # Include the returned business error and one contract field when the status masks it.
    _, body = received
    actual = body if isinstance(body, dict) else {}
    comparisons = [("http", (), (status, expected), received)]
    if "error" in actual or "error" in expected:
        comparisons.append(("error", ("error",), expected.get("error"), actual.get("error")))
    if status == 200 and expected:
        business = ("low", "high", "delta", "balance", "version", "serial", "generation", "known",
                    "seq", "revision", "posting_count", "net", "amount", "closed", "posted", "pending",
                    "pages", "rows", "events", "settlement", "state")
        name = next((key for key in business if key in expected), None)
        if name is None:
            # A response such as account opening only promises a private identifier. Its field
            # presence is enough to explain what was missing without quoting its value.
            name = next(iter(expected))
            want, got = True, name in actual
        else:
            want, got = expected[name], actual.get(name)
            if isinstance(want, (list, dict)):
                got = len(got) if type(got) is type(want) else None
                want = len(want)
        comparisons.append(("field", (name,), want, got))
    details = []
    for label, path, want, got in comparisons:
        try:
            differ(action, stage, path, want, got)
        except AssertionError as exc:
            details.append(f"{label}: {exc}")
    raise AssertionError(" | ".join(details))


def observe(action, stage, received, expected, status=200, exact=False):
    code, body = received
    if code != status:
        wrong_status(action, stage, received, expected, status)
    fields(action, stage, (), body, expected, exact or status >= 400)
    return body


def call(s, t, action, stage, expected, *, station=0, wire="v3", status=200, exact=False, **body):
    operation = body["report"] if action == "report" else action
    tenant_field = {"v1": "merchant", "v2": "account", "v3": "tenant"}[wire]
    try:
        result = s.send(action, {tenant_field: t, **body}, wire, station)
    except (OSError, ValueError) as exc:
        differ(operation, stage, (), (status, expected), str(exc))
    return observe(operation, stage, result, expected, status, exact)


def shipment(line, lot, ticket, units=1, offset=0):
    return {"line": line, "lot": list(lot), "ticket": ticket, "units": units, "offset": offset}


def cover(voucher, *lines):
    return {"voucher": voucher, "lines": list(lines)}


def form(lines, covers=(), book=BOOK, statement=STATEMENT, through=30):
    return {"book": book, "statement": statement, "through": through,
            "lines": list(lines), "covers": list(covers)}


def amount(line, marked, gross, covered=0):
    return {"line": line, "marked": marked, "gross": str(gross),
            "covered": str(covered), "net": str(gross - covered)}


def quotation(claim, version, cut, lower, upper):
    return {"claim": claim, "version": version, "cut": dict(cut),
            "low": str(sum(int(r["net"]) for r in lower)), "high": str(sum(int(r["net"]) for r in upper)),
            "lower": lower, "upper": upper}


def sealed(quote, edition, serial=1, previous=None, previous_high=0):
    return {**quote, "edition": edition, "serial": serial, "previous": previous,
            "delta": str(int(quote["high"]) - int(previous_high))}


def posting(doc, delivery):
    # In a serially posted chain, adding each sealed high difference leaves this high as the balance.
    return {"claim": doc["claim"], "edition": doc["edition"], "serial": doc["serial"],
            "delivery": delivery, "delta": doc["delta"], "balance": doc["high"]}


def archive_form(s, t, claim, version, notice, content):
    """The public handover contains accepted business content, independent of a new registration."""
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO recall_form(tenant,claim,version,notice,body) VALUES(?,?,?,?,?)",
                   (t, claim, version, notice, json.dumps(content, ensure_ascii=True, indent=1)))


def archive_seal(s, t, document):
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO recall_seal(tenant,claim,edition,serial,version,document) VALUES(?,?,?,?,?,?)",
                   (t, document["claim"], document["edition"], document["serial"], document["version"],
                    describe(document)))


def archive_post(s, t, result, *, still_unsigned=()):
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO recall_posting(tenant,claim,edition,delivery,receipt) VALUES(?,?,?,?,?)",
                   (t, result["claim"], result["edition"], result["delivery"], describe(result)))
        # Import the handover's explicit absence of signatures in the same transaction.
        db.executemany("DELETE FROM recall_acknowledgement WHERE tenant=? AND claim=? AND edition=?",
                       [(t, result["claim"], edition) for edition in still_unsigned])


def archive_ack(s, t, document):
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO recall_acknowledgement(tenant,claim,edition) VALUES(?,?,?)",
                   (t, document["claim"], document["edition"]))


def opening(s, t, warehouses=("E", "W")):
    call(s, t, "open", "开户准备历史货账", {"tenant": t}, stock={w: 20 for w in warehouses})


def bank_sources(s, t, sales=(), *, closed=True):
    """Create a reachable sealed trade packet, opened bank sheet and optionally its settlement."""
    for voucher, face in sales:
        call(s, t, "sale", "赔款票面入营业原账", {"order": voucher, "amount": str(face)},
             order=voucher, units=1, unit_minor=str(face), rate="1")
    revision = len(sales)
    draft = call(s, t, "clearance-draft", "营业凭据送口岸复核", {"packet": PACKET, "revision": revision},
                 packet=PACKET, revision=revision)
    digest = draft.get("digest")
    if not isinstance(digest, str) or len(digest) != 64:
        differ("clearance-draft", "营业凭据送口岸复核", ("digest",), 64, len(digest) if isinstance(digest, str) else 0)
    call(s, t, "clearance-seal", "封住银行使用的原营业票面", {"state": "sealed", "revision": revision},
         packet=PACKET, revision=revision, digest=digest)
    rows = [{"line": "到款", "refs": [v for v, _ in sales],
             "minor": str(sum(n for _, n in sales) or 1)}]
    call(s, t, "bank-open", "银行生成初稿", {"generation": 0, "closed": False}, statement=STATEMENT,
         packet=PACKET, flow="in", currency="CNY", lines=rows)
    if closed:
        call(s, t, "bank-close", "实际核销指定票号", {"generation": 1, "closed": True},
             statement=STATEMENT, decision="日终", base=0)
    return int(closed)


def origin_slips(s, t, entries, *, book=BOOK):
    for known, (notice, event) in enumerate(entries, 1):
        call(s, t, "origin-record", "按收文次序登记实物流转", {"notice": notice, "known": known},
             book=book, notice=notice, event=event)
    return len(entries)


def cost(s, t, seq, kind, ticket, **values):
    call(s, t, "lot-post", "财务补登采购成本凭据", {"seq": seq, "ticket": ticket},
         kind=kind, ticket=ticket, month="2025-07", **values)


def pair_mix(force_b=False):
    a = row(LOT_A, 1, (0, 0)) if force_b else row(LOT_A, 1)
    b = row(LOT_B, 1, (1, 1)) if force_b else row(LOT_B, 1)
    return mix(20, [row(RAW, 1), row(CLEAR, 1)], [a, b])


def pair_form(target="A"):
    return form([shipment("B", LOT_B, "采购乙"), shipment("A", LOT_A, "采购甲")],
                [cover(VOUCHER, target)])


def pair_quote(claim, target="A", version=1):
    cut = {"origin": 3, "cost": 2, "bank": 1}
    a = [amount("A", 1, 40, 40 if target == "A" else 0), amount("B", 0, 0)]
    b = [amount("A", 0, 0), amount("B", 1, 100, 40 if target == "B" else 0)]
    return quotation(claim, version, cut, a, b)


def paired_handover(s, tenant, claim="卷一", target="A", with_form=True):
    opening(s, tenant)
    bank_sources(s, tenant, [(VOUCHER, 40)])
    origin_slips(s, tenant, [("红单", receipt(10, RAW, 1, (1, 1))),
                             ("白单", receipt(11, CLEAR, 1, (0, 0))), ("分箱", pair_mix())])
    cost(s, tenant, 1, "receive", "采购甲", warehouse="E", units=1, minor="40")
    cost(s, tenant, 2, "receive", "采购乙", warehouse="W", units=1, minor="100")
    content = pair_form(target)
    if with_form:
        archive_form(s, tenant, claim, 1, FIRST, content)
    expected = pair_quote(claim, target)
    return content, expected["cut"], expected


def archived_queue(s, tenant, claim="卷一"):
    """Three reachable sealed receipts with deltas +100, -40, 0, none posted yet."""
    _, _, initial = paired_handover(s, tenant, claim)
    first = sealed(initial, "初封")
    archive_seal(s, tenant, first)
    archive_form(s, tenant, claim, 2, "更投乙箱", pair_form("B"))
    revised = pair_quote(claim, "B", 2)
    second = sealed(revised, "核减", 2, "初封", 100)
    third = sealed(revised, "复核零差", 3, "核减", 60)
    for doc in (second, third):
        archive_seal(s, tenant, doc)
    return first, second, third

