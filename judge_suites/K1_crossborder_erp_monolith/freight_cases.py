"""Public counter operations, each exercised with its own merchant and evidence."""

from fractions import Fraction

CASES = []


def register(name, criterion, execute):
    def scenario(service):
        execute(service, "F/" + name)

    scenario.__name__ = "freight_" + name
    scenario.__doc__ = criterion
    CASES.append(scenario)


def send(s, tenant, action, station=0, version="v3", **fields):
    return s.send(action, {"tenant": tenant, **fields}, version, station)


def ok(s, t, action, **fields):
    status, response = send(s, t, action, **fields)
    assert status == 200, f"{action}: expected HTTP 200, got {status}, {response}"
    return response


def setup(s, t, weights=(2, 3, 1), returned=0, lane="standard", names=("E", "W", "N")):
    stock = dict(zip(names, weights, strict=True))
    ok(s, t, "open", stock=stock)
    ok(s, t, "sale", order="A", units=sum(weights), unit_minor="1", rate="1", lane=lane)
    if returned:
        ok(s, t, "refund", order="A", return_ref="R", units=returned)
    return 1 + bool(returned)


def cost(value="7", rate="1", code="D"):
    return {"code": code, "minor": value, "rate": rate}


def packet(**extra):
    return {"order": "A", "basis": "retained", "charges": [cost()], **extra}


def expected(rows, charges, revision, basis, order="A"):
    components = [
        {"code": row["code"], "minor": str(round(Fraction(row["minor"]) * Fraction(row["rate"])))}
        for row in sorted(charges, key=lambda row: row["code"])
    ]
    total = sum(int(row["minor"]) for row in components)
    parts = [Fraction(abs(total) * units, sum(n for _, n in rows)) for _, units in rows]
    shares = [int(part) for part in parts]
    priority = sorted(range(len(rows)), key=lambda i: (-(parts[i] - shares[i]), i))
    for i in priority[: abs(total) - sum(shares)]:
        shares[i] += 1
    return {
        "order": order,
        "basis": basis,
        "revision": revision,
        "total": str(total),
        "charges": components,
        "lines": [
            {"warehouse": w, "units": n, "minor": str(-share if total < 0 else share)}
            for (w, n), share in zip(rows, shares, strict=True)
        ],
    }


def valuation(
    name, criterion, weights, costs, *, returned=0, basis="shipped", lane="standard", names=("E", "W", "N")
):
    def run(s, t):
        revision = setup(s, t, weights, returned, lane, names)
        keep = sum(weights) - (returned if basis == "retained" else 0)
        rows = []
        for w, n in zip(names, weights):
            if keep and n:
                used = min(keep, n)
                rows.append((w, used))
                keep -= used
        body = ok(s, t, "freight-quote", **packet(charges=costs, basis=basis))
        assert body == expected(rows, costs, revision, basis), body

    register(name, criterion, run)


valuation(
    "positive_remainder",
    "三仓按出货件数分摊正费用时，先取整，剩余的分给余数最大的仓，逐仓合计等于整单。",
    (1, 2, 3),
    [cost("5")],
)
valuation(
    "negative_remainder",
    "负费用先按绝对值分摊，再给每仓金额加负号。折让的合计须等于原负数。",
    (1, 2, 3),
    [cost("-5")],
)
valuation(
    "tie_lane_order",
    "两仓余数相同时按原发货先后补分；走 pacific 线路优先发货的 W 仓先得。",
    (2, 2, 2),
    [cost("2")],
    lane="pacific",
    names=("W", "N", "E"),
)
valuation(
    "smallest_unit",
    "只有一分可分且三仓都出过货时三行都保留，只有应得的那一仓记一分。",
    (1, 4, 2),
    [cost("1")],
)
valuation("even_tie", "每笔费用单独换汇，2.5 分按偶数取 2 分。", (2, 3, 1), [cost("5", "0.5")])
valuation(
    "negative_even_tie", "负数半分同样取最近的偶数，-2.5 分应回写 -2 分。", (2, 3, 1), [cost("-5", "0.5")]
)
valuation(
    "per_component",
    "两笔分别是半分的费用先各取偶再相加，两笔 0.5 分的合计为 0。",
    (3, 1, 2),
    [cost("1", "0.5", "B"), cost("1", "0.5", "A")],
)
valuation(
    "opposite_components",
    "同单附加费和折让分别换汇，保留两条有符号明细；金额相抵时仍返回各出货仓的零分行。",
    (1, 2, 3),
    [cost("-9", "1", "折让"), cost("9", "1", "包材")],
)
valuation(
    "wide_integer",
    "三十位原币整分参与分摊，回执总额和逐仓整分完整保留，不经浮点数。",
    (7, 1, 5),
    [cost("987654321098765432109876543211")],
)
valuation(
    "small_rate",
    "汇率可精确到小数点后十二位，乘以大额原币后再取整。",
    (1, 2, 1),
    [cost("900719925474099312345", "0.000000000123")],
)
valuation(
    "component_names",
    "附加费按费用代码的 Unicode 码点排序；带空格的代码保留原文。",
    (2, 3, 1),
    [cost("1", "2", "𠀀"), cost("4", "0.25", " Z "), cost("2", "1", "市")],
)
valuation(
    "partial_return",
    "retained 从最后发货的仓往前扣已退款件数；部分退仓只减实际退件数。",
    (4, 2, 3),
    [cost()],
    returned=2,
    basis="retained",
)
valuation(
    "empty_last_bin",
    "retained 排除退空的仓；连续跨两仓的退件须从后往前依次扣除。",
    (3, 4, 2),
    [cost()],
    returned=4,
    basis="retained",
)
valuation(
    "gross_after_return",
    "已部分退货的单按 shipped 试算，仍按最初发出的数量和出货顺序分摊。",
    (1, 3, 2),
    [cost("11")],
    returned=4,
)


def rejected(name, criterion, delta, *, action="freight-file", error="freight_packet", status=422):
    def run(s, t):
        setup(s, t)
        request = packet(ticket="audit", revision=1, **{})
        request.update(delta)
        actual = send(s, t, action, **request)
        assert actual == (status, {"error": error}), actual
        assert ok(s, t, "freight-ledger") == {"total": "0", "warehouses": {}}

    register(name, criterion, run)


rejected(
    "missing_basis", "费用单缺少有效计量口径时返回 422 freight_packet，费用账不增加记录。", {"basis": None}
)
rejected(
    "basis_spelling",
    "口径只接受 shipped、retained、returned，不能自行推断其他名称。非法口径返回 422 freight_packet。",
    {"basis": "returning"},
)
rejected(
    "list_required",
    "charges 要按数组传，单个对象不能代替数组，返回 422 freight_packet。",
    {"charges": cost()},
)
rejected("no_charges", "每单至少一笔费用，空数组返回 422 freight_packet。", {"charges": []})
rejected(
    "list_limit",
    "每单最多二十四笔费用，超过时整单返回 422 freight_packet。",
    {"charges": [cost(code="C" + str(i)) for i in range(25)]},
)
rejected(
    "malformed_line",
    "费用数组中的每笔都要是对象。即使前一笔正确，后面出现纯文本也整单返回 422 freight_packet。",
    {"charges": [cost(), "freight"]},
)
rejected(
    "missing_rate",
    "费用项目必须同时有 code、minor、rate，漏填汇率返回 422 freight_packet。",
    {"charges": [{"code": "VAT", "minor": "10"}]},
)
rejected(
    "extra_field",
    "费用项目多出未约定字段时返回 422 freight_packet，不能忽略后照常入账。",
    {"charges": [dict(cost(), units=5)]},
)
rejected("code_blank", "只含空白的费用代码返回 422 freight_packet。", {"charges": [cost(code=" \t ")]})
rejected(
    "code_width",
    "费用代码最多 96 个 UTF-8 字节，多字节文字按编码长度判，超限返回 422 freight_packet。",
    {"charges": [cost(code="费" * 33)]},
)
rejected(
    "duplicate_code",
    "同一单内费用代码不能重复；两条同名、不同金额也返回 422 freight_packet。",
    {"charges": [cost("1"), cost("2")]},
)
rejected(
    "numeric_minor",
    "原币金额用整分字符串；JSON 数字即使是整数也返回 422 freight_packet。",
    {"charges": [cost(5)]},
)
rejected(
    "leading_zero",
    "原币金额除了零本身不能有前导零；如 007 返回 422 freight_packet。",
    {"charges": [cost("007")]},
)
rejected(
    "fractional_minor",
    "原币分不允许小数或科学计数法；传 1.2 或 1e2 返回 422 freight_packet。",
    {"charges": [cost("1.2")]},
)
rejected(
    "amount_width",
    "原币金额最多三十位数字，符号不计。超出后返回 422 freight_packet。",
    {"charges": [cost("1" + "0" * 30)]},
)
rejected(
    "rate_number",
    "汇率必须是正的十进制字符串；JSON 数字返回 422 freight_packet。",
    {"charges": [cost("1", 2)]},
)
rejected("rate_zero", "零汇率不能用于制单，返回 422 freight_packet。", {"charges": [cost("2", "0.00")]})
rejected(
    "rate_precision",
    "汇率整数部分最多十二位，小数最多十二位，超出范围返回 422 freight_packet。",
    {"charges": [cost("2", "1.0000000000001")]},
)
rejected("ticket_blank", "归档号不能为空或全空白，返回 422 freight_packet。", {"ticket": " "})
rejected(
    "revision_text", "归档修订号使用非负 JSON 整数；数字字符串返回 422 freight_packet。", {"revision": "1"}
)
rejected(
    "stale_file",
    "首次归档时修订必须等于当前账册修订。过期返回 409 freight_stale，票号仍可用。",
    {"revision": 0},
    error="freight_stale",
    status=409,
)
rejected(
    "unknown_order",
    "当前商户从未出过的订单不能分摊，返回 404 unknown_order。",
    {"order": "missing"},
    error="unknown_order",
    status=404,
)


def persisted(name, criterion):
    def decorator(fn):
        def execute(s, t):
            setup(s, t)
            fn(s, t)

        register(name, criterion, execute)
        return fn

    return decorator


def filed(s, t, ticket="费用", **extra):
    body = {"ticket": ticket, "revision": 1, **packet(), **extra}
    return ok(s, t, "freight-file", **body)


@persisted(
    "receipt_shape",
    "归档响应带 ticket、order、basis、revision、total、charges、lines。金额以十进制整分字符串给出。",
)
def receipt_shape(s, t):
    assert filed(s, t) == dict(
        expected([("E", 2), ("W", 3), ("N", 1)], [cost()], 1, "retained"), ticket="费用"
    )


@persisted(
    "retained_all_closed", "全部退件后的 retained 返回 409 freight_empty，shipped 仍可还原原单费用。"
)
def retained_all_closed(s, t):
    ok(s, t, "refund", order="A", return_ref="all", units=6)
    assert send(s, t, "freight-quote", **packet()) == (409, {"error": "freight_empty"})
    assert sum(row["units"] for row in ok(s, t, "freight-quote", **packet(basis="shipped"))["lines"]) == 6


@persisted("file_after_rejection", "首次归档遇到过期修订，换为正确修订后同一票号可以入账一次。")
def file_after_rejection(s, t):
    wrong = send(s, t, "freight-file", **packet(ticket="再送", revision=0))
    assert wrong == (409, {"error": "freight_stale"})
    assert filed(s, t, "再送")["total"] == "7"


@persisted(
    "replay_after_sale", "同票同内容优先返回首次归档；之后收了一笔退货、营业修订已变也不重算或多记。"
)
def replay_after_sale(s, t):
    before = filed(s, t)
    ok(s, t, "refund", order="A", return_ref="later", units=2)
    assert filed(s, t, revision=0, station=1) == before


@persisted("rate_canonical", "同一费率写成 1.50 或 1.5、原币零写成 -0 或 0，应视作同一归档内容。")
def rate_canonical(s, t):
    before = filed(s, t, charges=[cost("-0", "1.50")])
    assert filed(s, t, revision=0, charges=[cost("0", "1.5")]) == before
    assert ok(s, t, "freight-ledger").get("warehouses") == {"E": "0", "W": "0", "N": "0"}


@persisted("reorder_charges", "费用项目换序重送属于相同内容，首次明细顺序和逐仓金额保持原样。")
def reorder_charges(s, t):
    rows = [cost(code="B"), cost("4", code="A")]
    before = filed(s, t, charges=rows)
    assert filed(s, t, charges=list(reversed(rows))) == before


@persisted(
    "basis_conflict", "已归档票号改变 shipped/retained 口径要返回 409 freight_conflict，即使尚无退货。"
)
def basis_conflict(s, t):
    filed(s, t)
    assert send(s, t, "freight-file", **packet(ticket="费用", revision=1, basis="shipped")) == (
        409,
        {"error": "freight_conflict"},
    )


@persisted("rate_conflict", "两种汇率即使恰好给出同一分摊金额，同一票号换汇率也返回 409 freight_conflict。")
def rate_conflict(s, t):
    filed(s, t, charges=[cost("1", "1.01")])
    assert send(s, t, "freight-file", **packet(ticket="费用", revision=1, charges=[cost("1", "1.02")])) == (
        409,
        {"error": "freight_conflict"},
    )


@persisted("code_conflict", "金额相同也不能用旧票号替换已归档的费用代码，返回 409 freight_conflict。")
def code_conflict(s, t):
    filed(s, t)
    assert send(s, t, "freight-file", **packet(ticket="费用", revision=1, charges=[cost(code="misc")])) == (
        409,
        {"error": "freight_conflict"},
    )


@persisted("withdrawn_visible", "撤销后保留原票和逐仓明细，跨柜台查询的 withdrawn 为 true。")
def withdrawn_visible(s, t):
    before = filed(s, t)
    ok(s, t, "freight-withdraw", ticket="费用", revision=1)
    assert ok(s, t, "freight-view", ticket="费用", station=1) == dict(before, withdrawn=True)


@persisted("withdraw_stale", "有效票第一次撤销时核对营业修订，过期返回 409 freight_stale，票据仍然有效。")
def withdraw_stale(s, t):
    filed(s, t)
    assert send(s, t, "freight-withdraw", ticket="费用", revision=0) == (409, {"error": "freight_stale"})
    assert not ok(s, t, "freight-view", ticket="费用")["withdrawn"]


@persisted("withdraw_replay", "重复撤销同一票号返回首次撤销的内容，不因旧修订而再次冲账。")
def withdraw_replay(s, t):
    filed(s, t)
    original = ok(s, t, "freight-withdraw", ticket="费用", revision=1)
    assert ok(s, t, "freight-withdraw", ticket="费用", revision=0, station=1) == original


@persisted("no_resurrection", "撤销后重放原始归档返回首次归档回执，但费用账继续排除这张票。")
def no_resurrection(s, t):
    original = filed(s, t)
    ok(s, t, "freight-withdraw", ticket="费用", revision=1)
    assert filed(s, t) == original
    assert ok(s, t, "freight-ledger") == {"total": "0", "warehouses": {}}


@persisted("unknown_note", "查看和撤销未登记的费用票都返回 404 freight_note。")
def unknown_note(s, t):
    for op in ("freight-view", "freight-withdraw"):
        assert send(s, t, op, ticket="x", revision=1) == (404, {"error": "freight_note"})


@persisted("ledger_groups", "费用账按仓汇总仍有效的所有票，负费用抵扣正费用，仓级合计与总额一致。")
def ledger_groups(s, t):
    filed(s, t, charges=[cost("11")])
    filed(s, t, "credit", charges=[cost("-3")])
    p = expected([("E", 2), ("W", 3), ("N", 1)], [cost("11")], 1, "retained")
    q = expected([("E", 2), ("W", 3), ("N", 1)], [cost("-3")], 1, "retained")
    shares = {
        a["warehouse"]: str(int(a["minor"]) + int(b["minor"])) for a, b in zip(p["lines"], q["lines"])
    }
    assert ok(s, t, "freight-ledger", station=1) == {"total": "8", "warehouses": shares}


@persisted(
    "zero_balance_rows", "有效票正负相抵时已参与的仓仍显示零余额；仅撤销其中一票后按剩余有效票重算。"
)
def zero_balance_rows(s, t):
    filed(s, t, "one")
    filed(s, t, "minus", charges=[cost("-7")])
    assert ok(s, t, "freight-ledger") == {"total": "0", "warehouses": {"E": "0", "W": "0", "N": "0"}}
    ok(s, t, "freight-withdraw", ticket="minus", revision=1)
    assert ok(s, t, "freight-ledger")["total"] == "7"


@persisted("fresh_terminal", "另一台柜台重启后仍能读取冻结的费用票和对应费用账。")
def fresh_terminal(s, t):
    before = filed(s, t)
    s.restart(1)
    assert ok(s, t, "freight-view", ticket="费用", station=1) == dict(before, withdrawn=False)
    assert ok(s, t, "freight-ledger", station=1).get("warehouses") == {"E": "2", "W": "4", "N": "1"}


@persisted("tenant_partition", "不同商户可以使用同一归档号；任一方撤销费用不得改动另一方的费用账。")
def tenant_partition(s, t):
    other = t + "-other"
    setup(s, other)
    filed(s, t)
    filed(s, other, charges=[cost("19")])
    ok(s, t, "freight-withdraw", ticket="费用", revision=1)
    assert ok(s, t, "freight-ledger") == {"total": "0", "warehouses": {}}
    assert ok(s, other, "freight-ledger")["total"] == "19"


@persisted(
    "parallel_conflict",
    "两个柜台同时用相同票号归档不同金额时，一张成功，另一张返回 409，账上只出现胜出的金额。",
)
def parallel_conflict(s, t):
    calls = [
        (
            "freight-file",
            dict(tenant=t, **packet(ticket="split", revision=1, charges=[cost(str(i))])),
            "v3",
            i % 2,
        )
        for i in (1, 2)
    ]
    answers = s.simultaneous(calls)
    assert sorted(status for status, _ in answers) == [200, 409]
    assert ok(s, t, "freight-ledger")["total"] == next(
        body["total"] for status, body in answers if status == 200
    )


@persisted(
    "customer_ids",
    "票号和费用代码保留原始空格、前导零和 Unicode 内容；没有请求过的相似票号不能读到这张票。",
)
def customer_ids(s, t):
    ticket = " 0007001 "
    costs = [cost(code=" 港費 ")]
    filed(s, t, ticket, charges=costs)
    assert send(s, t, "freight-view", ticket="0007001") == (404, {"error": "freight_note"})
    assert ok(s, t, "freight-view", ticket=ticket)["charges"] == [{"code": " 港費 ", "minor": "7"}]


@persisted(
    "old_counter",
    "v1 的 merchant/number/cutoff、v2 的 account/order_no/book_revision 与 v3 使用同一张归档票和逐仓回执。",
)
def old_counter(s, t):
    body = packet(ticket="001", revision=1)
    old = {"merchant": t, "number": body.pop("order"), "cutoff": body.pop("revision"), **body}
    status, first = s.send("freight-file", old, "v1")
    assert status == 200
    newer = {"account": t, "order_no": "A", "book_revision": 0, **body}
    assert s.send("freight-file", newer, "v2", 1) == (200, first)
    assert first["basis"] == "retained"


@persisted("separate_books", "试算、归档和撤销只动费用账。营业修订、原销售金额、逐仓营业库存一直保持原值。")
def separate_books(s, t):
    before = ok(s, t, "snapshot")
    filed(s, t)
    assert ok(s, t, "freight-ledger")["total"] == "7"
    ok(s, t, "freight-withdraw", ticket="费用", revision=before["revision"])
    assert ok(s, t, "freight-ledger") == {"total": "0", "warehouses": {}}
    assert ok(s, t, "snapshot", station=1) == before

# Scenarios in the same row share one scoring outcome. Each original input still runs.
GROUPS = (
    ('split_signed_remainder', ('positive_remainder', 'negative_remainder')),
    ('split_priority', ('tie_lane_order', 'smallest_unit')),
    ('currency_half_even', ('even_tie', 'negative_even_tie')),
    ('per_component_sign', ('per_component', 'opposite_components')),
    ('decimal_precision', ('wide_integer', 'small_rate')),
    ('outstanding_basis', ('partial_return', 'empty_last_bin', 'gross_after_return')),
    ('basis_fields', ('missing_basis', 'basis_spelling')),
    ('charge_list', ('list_required', 'no_charges', 'list_limit')),
    ('charge_schema', ('malformed_line', 'missing_rate', 'extra_field')),
    ('unique_fee_codes', ('code_blank', 'code_width', 'duplicate_code')),
    ('minor_format', ('numeric_minor', 'leading_zero', 'fractional_minor', 'amount_width')),
    ('rate_format', ('rate_number', 'rate_zero', 'rate_precision')),
    ('document_fields', ('ticket_blank', 'revision_text')),
    ('filing_fingerprint', ('basis_conflict', 'rate_conflict', 'code_conflict')),
    ('withdraw_lifecycle', ('withdraw_replay', 'no_resurrection')),
    ('business_identity', ('customer_ids', 'old_counter')),
    ('filing_semantic_replay', ('replay_after_sale', 'rate_canonical', 'reorder_charges')),
)


def group_cases(cases):
    indexed = {case.__name__.removeprefix("freight_"): case for case in cases}
    members = {name for _, names in GROUPS for name in names}
    scored = [case for name, case in indexed.items() if name not in members]
    for label, names in GROUPS:
        def grouped(service, names=names):
            errors = []
            for name in names:
                try:
                    indexed[name](service)
                except AssertionError as exc:
                    errors.append(str(exc) or "unexpected response")
            assert not errors, " | ".join(errors)
        grouped.__name__ = "freight_" + label
        scored.append(grouped)
    return scored


CASES = group_cases(CASES)
