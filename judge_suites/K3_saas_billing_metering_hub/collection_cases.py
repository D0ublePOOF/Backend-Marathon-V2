"""Invoice collection scenarios. Dates and expected cents use independent oracles."""

from datetime import datetime, timedelta, timezone
from fractions import Fraction
from race import burst

CASES = []


def register(key, criterion, fn):
    CASES.append((key, criterion, fn))


def counter(d, op, **data):
    return d("POST", "/counter/" + op, {"tenant": "A", **data})


def collections(d, op, version="v3", **data):
    return d("POST", "/collections/" + version + "/" + op, {"tenant": "A", **data})


def accepted(result, status):
    code, body = result
    assert code == status, (code, body)
    return body


def create_account(d, qty=3):
    accepted(counter(d, "enroll", plan="Field"), 201)
    accepted(counter(d, "usage", id="May-usage", at="2025-05-02T12:00:00Z", qty=qty), 201)
    return accepted(counter(d, "issue", id="May", period="2025-05"), 201)


def calendar(d, name="book", start="2025-05", count=6, day=15, hour=12, offset=0, expect="0"):
    return accepted(
        d(
            "POST",
            "/calendar/v3/save",
            dict(
                tenant="A",
                schedule=name,
                start=start,
                count=count,
                day=day,
                hour=hour,
                offset=offset,
                expect=expect,
            ),
        ),
        201,
    )


def spec(**fields):
    return {
        "invoice": "May",
        "schedule": "book",
        "revision": "1",
        "start": "2025-05",
        "convention": "none",
        "weights": ["1", "2", "4"],
        **fields,
    }


def install(d, plan="collection", **fields):
    return accepted(collections(d, "issue", **spec(plan=plan, **fields)), 201)


def amount(d, op, payment, **fields):
    return collections(d, op, plan="collection", payment=payment, **fields)


def terms_case(key, criterion, definition, term, expected_date):
    def run(counters, shared):
        desk = shared
        book = "calendar/" + key
        source = {"start": "2025-05", "day": 31, "hour": 12, "offset": 0, "count": 3, **definition}
        calendar(desk, book, **source)
        body = accepted(
            collections(
                desk, "preview", **spec(schedule=book, start=source["start"], weights=["1"], **term)
            ),
            200,
        )
        zone = timezone(timedelta(minutes=source["offset"]))
        due = int(
            datetime.fromisoformat(expected_date).replace(hour=source["hour"], tzinfo=zone).timestamp()
        )
        assert body["installments"] == [
            dict(period=source["start"], date=expected_date, due=due, minor="30")
        ]

    register(key, criterion, run)


terms_case(
    "modified_month_end",
    "月末遇周六，modified_following 如果顺延跨月应改向前找本月营业日。",
    {},
    {"convention": "modified_following"},
    "2025-05-30",
)
terms_case(
    "preceding_weekend",
    "preceding 遇周日向前跳过周六，按本地日期回到周五。",
    {"start": "2025-06", "day": 1},
    {"convention": "preceding"},
    "2025-05-30",
)
terms_case(
    "modified_start",
    "月初周日采用 modified_preceding 时，向前会进入上月，改向后找本月营业日。",
    {"start": "2025-06", "day": 1},
    {"convention": "modified_preceding", "holidays": ["2025-06-02"]},
    "2025-06-03",
)
terms_case(
    "following_closure",
    "following 顺延时应跳过周末后紧接的休市日。",
    {},
    {"convention": "following", "holidays": ["2025-06-02"]},
    "2025-06-03",
)
terms_case(
    "preceding_closure",
    "连续多个休市日挨着周末，向前逐日寻找，直到真实营业日。",
    {"start": "2025-06", "day": 2},
    {"convention": "preceding", "holidays": ["2025-06-02", "2025-05-30", "2025-05-29"]},
    "2025-05-28",
)
terms_case(
    "cross_year",
    "跨年顺延时继续使用下一年的休市表，不能在十二月重新开始。",
    {"start": "2025-12", "day": 31},
    {"convention": "following", "holidays": ["2025-12-31", "2026-01-01"]},
    "2026-01-02",
)
terms_case(
    "february_common",
    "非闰年设置每月 31 日，先落在二月最后一天，再按约定顺延。",
    {"start": "2026-02"},
    {"convention": "modified_following"},
    "2026-02-27",
)
terms_case(
    "february_leap",
    "闰年二月按 29 日封账，不能把第 31 日滚进三月。",
    {"start": "2028-02"},
    {"convention": "none"},
    "2028-02-29",
)
terms_case(
    "offset_east",
    "正半小时时区按当地零点定期日，due 存为精确 UTC 秒，可落在前一 UTC 日。",
    {"day": 1, "hour": 0, "offset": 330},
    {"convention": "none"},
    "2025-05-01",
)
terms_case(
    "offset_west",
    "负时区的当地深夜可以落在下一 UTC 日，回执 date 仍是当地日期。",
    {"day": 23, "hour": 23, "offset": -480},
    {"convention": "none"},
    "2025-05-23",
)
terms_case(
    "east_weekend",
    "最东允许时区 +840 按当地星期几调整，周日零点不能按 UTC 的周六判定。",
    {"start": "2025-06", "day": 1, "hour": 0, "offset": 840},
    {"convention": "following"},
    "2025-06-02",
)
terms_case(
    "west_holiday",
    "负半小时时区的休市表按当地日期命中，同一绝对时刻的 UTC 日期不参与匹配。",
    {"day": 30, "hour": 23, "offset": -210},
    {"convention": "following", "holidays": ["2025-05-30"]},
    "2025-06-02",
)
terms_case(
    "lag_then_roll",
    "先加 lag 个当地自然日，再按营业日规则调整，即使宽限期横跨周末。",
    {"day": 29},
    {"convention": "preceding", "lag": 2},
    "2025-05-30",
)
terms_case(
    "lag_reference_month",
    "modified 规则以加完 lag 的月份判断是否跨月，而非原始账期月份。",
    {"day": 30},
    {"convention": "modified_following", "lag": 2, "holidays": ["2025-06-02"]},
    "2025-06-03",
)
terms_case(
    "no_adjust",
    "none 原样保留周末或休市日，即使该日同时出现在 holidays；换算时仍保留当地整点。",
    {"hour": 1, "offset": 60},
    {"convention": "none", "holidays": ["2025-05-31"]},
    "2025-05-31",
)
terms_case(
    "leap_century",
    "2100 年没有闰日，远期二月的账期与 UTC 截止秒也要正确。",
    {"start": "2100-02", "offset": 330},
    {"convention": "none"},
    "2100-02-28",
)
terms_case(
    "holiday_into_month",
    "modified_following 遇连续休市延至下月，要从原日重新往前找，前方休市日同样跳过。",
    {"day": 29},
    {"convention": "modified_following", "holidays": ["2025-05-29", "2025-05-30", "2025-05-28"]},
    "2025-05-27",
)
terms_case(
    "roll_from_adjusted_day",
    "账期行的 period 保留原账期，即使加 31 天并向前调整后到期日已经进入下个月。",
    {"day": 1, "offset": 120},
    {"convention": "preceding", "lag": 31},
    "2025-05-30",
)
terms_case(
    "hour_preserved",
    "调整日期时保留配置中的当地小时，不能改成午夜或把偏移算两次。",
    {"day": 31, "hour": 22, "offset": 345},
    {"convention": "preceding"},
    "2025-05-30",
)
terms_case(
    "nonbusiness_chain",
    "向后查找不只扫描邻近一个周末；跨越两周的连续休市应走到实际开市日。",
    {"day": 16},
    {"convention": "following", "holidays": ["2025-05-" + str(n) for n in range(16, 27)]},
    "2025-05-27",
)


def weights_case(key, criterion, weights):
    def run(counters, shared):
        result = accepted(collections(shared, "preview", **spec(weights=weights)), 200)
        used = settled = 0
        amounts = []
        denom = sum(map(int, weights))
        for x in weights:
            used += int(x)
            target = round(Fraction(30 * used, denom))
            amounts.append(str(target - settled))
            settled = target
        assert [r["minor"] for r in result["installments"]] == amounts
        assert result["principal"] == "30"

    register(key, criterion, run)


weights_case(
    "cumulative_even_up", "分期应收按累计份额取最近偶数，7.5 分向上取 8，再用累计差额算本期。", ["1", "3"]
)
weights_case("cumulative_even_down", "累计 22.5 分向下取偶得到 22；最后一期补足到发票总额。", ["3", "1"])
weights_case("zero_first", "允许首期权重为零，该期仍列在计划内且按零分记账。", ["0", "1", "2"])
weights_case("zero_middle", "中间月份的零份额必须保留原位置，不影响后续累积比例。", ["1", "0", "2"])
weights_case("zero_tail", "末期份额为零时，尾款应在之前的非零期结清。", ["1", "4", "0"])
weights_case(
    "weights_width",
    "权重可用十二位十进制整数字符串，累计和与乘积按整数精确计算。",
    ["999999999999", "1", "999999999998", "1"],
)
weights_case(
    "thin_share", "非常小的非零份额四舍六入到零时保留本期，累计差额由以后的期次承接。", ["1", "1000", "1"]
)
weights_case(
    "cumulative_differences",
    "多期零头要取相邻累计金额之差；不能每期单独取整后把差全塞给末期。",
    ["1", "2", "3", "4", "5", "6"],
)
weights_case(
    "scale_invariance",
    "所有权重同比放大不改变分期金额；相同比例的不同大小整数应给出同样的各期整分。",
    ["40000000", "70000000", "20000000"],
)
weights_case(
    "single_nonzero", "只有一个非零权重时，整张发票的全部金额归该期，其余期间为零。", ["0", "0", "5", "0"]
)


def invalid(key, criterion, fields, expected="collection_packet", status=422):
    def run(counters, shared):
        actual = collections(shared, "preview", **spec(**fields))
        assert actual == (status, {"error": expected}), actual

    register(key, criterion, run)


invalid("weights_list", "weights 必须是数组，单个字符串不能代替数组。", {"weights": "12"})
invalid("weights_empty", "分期计划至少一期，空份额表返回 422 collection_packet。", {"weights": []})
invalid(
    "weights_long", "一张计划最多二十四期，过长的份额表在读日历前就应返回 422。", {"weights": ["1"] * 25}
)
invalid(
    "weights_all_zero",
    "所有期的权重之和必须大于零；不能为整张票建一个总权重为零的计划。",
    {"weights": ["0", "0"]},
)
invalid("weights_numeric", "每个权重使用十进制字符串，JSON 数字和布尔值都不能代替。", {"weights": [2]})
invalid("weights_sign", "权重不接受负号，不得把负数改为绝对值后受理。", {"weights": ["-2"]})
invalid(
    "weights_leading",
    "零以外的权重不能有前导零，报文非法时返回 422 collection_packet。",
    {"weights": ["01"]},
)
invalid(
    "weights_oversize", "单期权重最多十二位，不能将超长数字截断后受理。", {"weights": ["1000000000000"]}
)
invalid(
    "unsupported_mode",
    "营业日约定只接受 none、following、preceding、modified_following、modified_preceding。其他名称报 422。",
    {"convention": "closest"},
)
invalid("negative_lag", "lag 的范围是 0–31 个自然日，负数不能表示提前催收。", {"lag": -1})
invalid("lag_wire", "lag 须使用 JSON 整数，数字字符串或布尔值均返回 422 collection_packet。", {"lag": "1"})
invalid(
    "holiday_list",
    "holidays 是最多 366 项的 ISO 日期数组，不能传一个日期字符串代替数组。",
    {"holidays": "2025-05-15"},
)
invalid(
    "holiday_invalid_date",
    "休市日期必须真实存在，2025-02-29 等无效公历日期不得滚到下个月。",
    {"holidays": ["2025-02-29"]},
)
invalid(
    "holiday_spelling",
    "休市日期按 YYYY-MM-DD 原样传，不接受单数字月份或紧凑日期形式。",
    {"holidays": ["20250516"]},
)
invalid(
    "revision_wire",
    "日历 revision 是正十进制字符串，数字、前导零和超过有符号 64 位上限均非法。",
    {"revision": 1},
)
invalid(
    "period_format",
    "start 按 YYYY-MM 传，月份超出 01–12 或位数不足返回 422 collection_packet。",
    {"start": "2025-13"},
)
invalid(
    "calendar_absent",
    "找不到指定日历或者指定历史修订时返回 404 collection_calendar，不能取最新地址。",
    {"revision": "9"},
    "collection_calendar",
    404,
)
invalid(
    "invoice_absent",
    "本租户未开过的票返回 404 collection_invoice。",
    {"invoice": "unknown"},
    "collection_invoice",
    404,
)
invalid(
    "before_invoice",
    "首个催收账期早于发票账期返回 409 collection_window。",
    {"start": "2025-04"},
    "collection_window",
    409,
)
invalid(
    "horizon",
    "历史日历余下月份不足时，整张试算返回 409 collection_window，不能只列能找到的几期。",
    {"start": "2025-10", "weights": ["1", "1"]},
    "collection_window",
    409,
)


def scenario(key, criterion):
    def decorate(fn):
        def run(counters, shared):
            a, b, fresh = counters
            create_account(a)
            calendar(a)
            fn(a, b, fresh)

        register(key, criterion, run)
        return fn

    return decorate


@scenario(
    "frozen_calendar", "同名日历发布新修订后，指明旧 revision 的计划按旧截止日生成，不能改取最新日历。"
)
def frozen_calendar(a, b, _):
    calendar(a, day=28, expect="1")
    reply = install(b)
    assert reply["revision"] == "1" and reply["installments"][0]["date"] == "2025-05-15"


@scenario("invoice_void", "未建计划的发票已撤销时，试算和正式制单均返回 409 collection_void。")
def invoice_void(a, b, _):
    accepted(counter(a, "void", id="May"), 200)
    assert collections(b, "preview", **spec()) == (409, {"error": "collection_void"})
    assert collections(b, "issue", **spec(plan="P")) == (409, {"error": "collection_void"})


@scenario("receipt_status", "计划首次成功是 201，同票同正文的下一次提交是 200 并逐字段返回原回执。")
def receipt_status(a, b, _):
    initial = install(a)
    assert collections(b, "issue", **spec(plan="collection")) == (200, initial)


@scenario("semantic_calendar", "holidays 的顺序及重复日期不改变语义，缺省 lag 与显式 0 也应复用同一工单。")
def semantic_calendar(a, b, _):
    origin = install(a, holidays=["2025-06-15", "2025-05-15"])
    assert collections(
        b, "issue", **spec(plan="collection", holidays=["2025-05-15", "2025-06-15", "2025-06-15"], lag=0)
    ) == (200, origin)


@scenario(
    "weight_conflict",
    "即使分期总额相同，改动有序 weights 后用旧计划号重送也要返回 409 collection_conflict。",
)
def weight_conflict(a, b, _):
    install(a)
    assert collections(b, "issue", **spec(plan="collection", weights=["4", "2", "1"])) == (
        409,
        {"error": "collection_conflict"},
    )


@scenario("calendar_conflict", "已登记的计划号换日历修订时先判同票冲突，返回 409 collection_conflict。")
def calendar_conflict(a, b, _):
    install(a)
    assert collections(b, "issue", **spec(plan="collection", revision="7")) == (
        409,
        {"error": "collection_conflict"},
    )


@scenario(
    "one_plan_per_invoice",
    "同一租户一张发票仅登记一张催收计划；另换计划号报 409 collection_assigned，原票可查。",
)
def one_plan_per_invoice(a, b, _):
    initial = install(a)
    assert collections(b, "issue", **spec(plan="B")) == (409, {"error": "collection_assigned"})
    assert collections(b, "show", plan="collection") == (200, initial)


@scenario("missing_plan", "按未知计划号查详情、查账、付款或撤款均返回 404 collection_plan。")
def missing_plan(a, b, _):
    for op in ("show", "statement", "post", "reverse"):
        assert collections(a, op, plan="absent", payment="x", minor="2") == (
            404,
            {"error": "collection_plan"},
        )


@scenario("identity", "计划号、回款号保留首尾空白和前导零，外观相似的另一个号码不会命中。")
def identity(a, b, _):
    p = install(a, " 0007 ")
    assert p["plan"] == " 0007 "
    assert collections(b, "show", plan="0007") == (404, {"error": "collection_plan"})


@scenario(
    "old_editions",
    "v1 用 sheet/bill/book/edition/parts 和 v2 用 batch/document/calendar/version/shares 可办理同一计划，编号原文跨柜台保留。",
)
def old_editions(a, b, _):
    v1 = dict(
        account="A",
        sheet=" 082 ",
        bill="May",
        book="book",
        edition="1",
        parts=["1", "2"],
        roll="none",
        first="2025-05",
    )
    code, initial = a("POST", "/collections/v1/issue", v1)
    assert code == 201 and initial["plan"] == " 082 "
    v2 = dict(
        namespace="A",
        batch=" 082 ",
        document="May",
        calendar="book",
        version="1",
        shares=["1", "2"],
        adjustment="none",
        cycle="2025-05",
    )
    assert b("POST", "/collections/v2/issue", v2) == (200, initial)


@scenario(
    "alias_collision",
    "同一报文同时交旧字段及其新字段时返回 422 collection_packet，不能靠 JSON 的字段顺序决定归谁。",
)
def alias_collision(a, b, _):
    args = spec(plan="P", sheet="X")
    assert collections(b, "issue", "v1", **args) == (422, {"error": "collection_packet"})


@scenario(
    "partial_payment",
    "回款先抵最早未还期，金额跨过一期时只有余数抵下一期；账单同时列出 paid、outstanding、remaining 和流水。",
)
def partial_payment(a, b, _):
    install(a, weights=["1", "2", "3"])
    accepted(amount(b, "post", "bank-A", minor="8"), 201)
    assert accepted(collections(a, "statement", plan="collection"), 200) == {
        "plan": "collection",
        "paid": "8",
        "outstanding": "22",
        "remaining": ["0", "7", "15"],
        "payments": [dict(payment="bank-A", minor="8", reversed=False)],
    }


@scenario("pay_nonpositive", "新回款必须是正整分字符串；零、负数和 JSON 数字都返回 422，不能占用回执号。")
def pay_nonpositive(a, b, _):
    install(a)
    for val in ("0", "-1", 2):
        assert amount(b, "post", "bad", minor=val) == (422, {"error": "collection_packet"})
    assert amount(a, "post", "bad", minor="1")[0] == 201


@scenario(
    "pay_limit", "新回款超过当前欠款时报 409 collection_overpaid。随后同一回款号按可接受金额提交可以成功。"
)
def pay_limit(a, b, _):
    install(a)
    assert amount(b, "post", "wire", minor="31") == (409, {"error": "collection_overpaid"})
    assert amount(a, "post", "wire", minor="30")[0] == 201


@scenario("payment_replay", "同一回款号和金额应返回首次回款时的 outstanding，即使之后还有其他回款。")
def payment_replay(a, b, _):
    install(a)
    initial = accepted(amount(a, "post", "first", minor="4"), 201)
    accepted(amount(b, "post", "second", minor="8"), 201)
    assert amount(b, "post", "first", minor="4") == (200, initial)


@scenario(
    "payment_conflict", "同一回款号换金额必须返回 409 collection_payment_conflict，原余额不能被冲掉。"
)
def payment_conflict(a, b, _):
    install(a)
    accepted(amount(a, "post", "first", minor="4"), 201)
    assert amount(b, "post", "first", minor="8") == (409, {"error": "collection_payment_conflict"})


@scenario(
    "reverse_idempotent", "撤销已经收到的款项返回 plan、payment、minor、reversed；重复撤销仍返回同一回执。"
)
def reverse_idempotent(a, b, _):
    install(a)
    accepted(amount(a, "post", "x", minor="3"), 201)
    expected = dict(plan="collection", payment="x", minor="3", reversed=True)
    assert amount(b, "reverse", "x") == (200, expected)
    assert amount(a, "reverse", "x") == (200, expected)


@scenario("missing_payment", "有效计划内撤销没收到的回款应返回 404 collection_payment，并保持计划欠款。")
def missing_payment(a, b, _):
    install(a)
    assert amount(a, "reverse", "unknown") == (404, {"error": "collection_payment"})


@scenario(
    "reverse_earlier",
    "撤销早先一笔后，按仍有效的累计回款从最早分期重新抵扣；流水保留原接收顺序和撤销标记。",
)
def reverse_earlier(a, b, _):
    install(a, weights=["1", "1", "1"])
    accepted(amount(a, "post", "first", minor="17"), 201)
    accepted(amount(b, "post", "second", minor="6"), 201)
    accepted(amount(a, "reverse", "first"), 200)
    stmt = accepted(collections(b, "statement", plan="collection"), 200)
    assert stmt.get("remaining") == ["4", "10", "10"]
    assert [(r["payment"], r["reversed"]) for r in stmt["payments"]] == [("first", True), ("second", False)]


@scenario("replay_after_reverse", "先撤回款再重送原请求时返回首次付款回执，不能把撤回的金额再次计入 paid。")
def replay_after_reverse(a, b, _):
    install(a)
    before = accepted(amount(a, "post", "ticket", minor="9"), 201)
    accepted(amount(b, "reverse", "ticket"), 200)
    assert amount(a, "post", "ticket", minor="9") == (200, before)
    assert accepted(collections(b, "statement", plan="collection"), 200)["paid"] == "0"


@scenario(
    "void_after_plan",
    "发票作废后仍能查看冻结计划并撤销旧回款。新回款报 409 collection_void，旧付款可重放。",
)
def void_after_plan(a, b, _):
    plan = install(a)
    paid = accepted(amount(a, "post", "x", minor="4"), 201)
    accepted(counter(b, "void", id="May"), 200)
    assert amount(a, "post", "y", minor="1") == (409, {"error": "collection_void"})
    assert amount(a, "post", "x", minor="4") == (200, paid)
    assert amount(b, "reverse", "x")[0] == 200
    assert collections(b, "show", plan="collection") == (200, plan)


@scenario("wire_race", "两名出纳同时交不同回款号，各自金额合计大于欠款时只允许一笔成功；另一笔报 409。")
def wire_race(a, b, _):
    install(a)
    results = burst(
        [lambda: amount(a, "post", "P", minor="20"), lambda: amount(b, "post", "Q", minor="20")]
    )
    assert sorted(code for code, _ in results) == [201, 409]
    assert accepted(collections(b, "statement", plan="collection"), 200)["outstanding"] == "10"


@scenario(
    "cross_plan_payment", "回款号在租户内唯一，把别的计划已用的回款号转到当前计划，付款与撤款都应返回 409。"
)
def cross_plan_payment(a, b, _):
    install(a)
    accepted(amount(a, "post", "transfer", minor="7"), 201)
    accepted(counter(b, "usage", id="jun", at="2025-06-01T12:00:00Z", qty=1), 201)
    accepted(counter(b, "issue", id="Jun", period="2025-06"), 201)
    install(a, "second", invoice="Jun", start="2025-06")
    for op in ("post", "reverse"):
        assert collections(b, op, plan="second", payment="transfer", minor="7") == (
            409,
            {"error": "collection_payment_conflict"},
        )


@scenario(
    "separate_ledger",
    "催收分期、缴款和撤款只写催收台账。费用账的发票、postings 和 balance 保持原来的已开票值。",
)
def separate_ledger(a, b, _):
    before = accepted(counter(a, "book"), 200)
    install(a)
    accepted(amount(b, "post", "ledger", minor="10"), 201)
    assert accepted(collections(a, "statement", plan="collection"), 200).get("remaining") == [
        "0",
        "3",
        "17",
    ]
    assert accepted(counter(b, "book"), 200) == before


@scenario(
    "frozen_on_restart",
    "柜台重启后，从首次回执重印未修改的到期计划及贷款余款；不受后续日历和套餐变动影响。",
)
def frozen_on_restart(a, b, fresh):
    original = install(a)
    accepted(amount(b, "post", "receipt", minor="3"), 201)
    accepted(counter(b, "plan", plan="Studio"), 200)
    calendar(a, day=22, expect="1")
    with fresh() as cold:
        assert collections(cold, "show", plan="collection") == (200, original)
        current = accepted(collections(cold, "statement", plan="collection"), 200)
        assert current.get("payments") == [dict(payment="receipt", minor="3", reversed=False)]

# Scenarios in the same row share one scoring outcome. Each original input still runs.
GROUPS = (
    ('modified_month', ('modified_month_end', 'modified_start')),
    ('business_holidays', ('following_closure', 'preceding_closure', 'holiday_into_month', 'nonbusiness_chain')),
    ('local_offset', ('offset_east', 'offset_west', 'east_weekend', 'west_holiday', 'hour_preserved')),
    ('leap_months', ('february_common', 'february_leap', 'leap_century')),
    ('lag_and_roll', ('lag_then_roll', 'lag_reference_month', 'roll_from_adjusted_day')),
    ('even_installments', ('cumulative_even_up', 'cumulative_even_down')),
    ('zero_share_positions', ('zero_first', 'zero_middle', 'zero_tail', 'single_nonzero')),
    ('large_ratios', ('weights_width', 'thin_share', 'scale_invariance')),
    ('weight_shape', ('weights_list', 'weights_empty', 'weights_long', 'weights_all_zero')),
    ('weight_spelling', ('weights_numeric', 'weights_sign', 'weights_leading', 'weights_oversize')),
    ('term_settings', ('unsupported_mode', 'negative_lag', 'lag_wire')),
    ('holiday_shape', ('holiday_list', 'holiday_invalid_date', 'holiday_spelling')),
    ('calendar_range', ('before_invoice', 'horizon')),
    ('calendar_reference_format', ('revision_wire', 'period_format')),
)


def group_cases(cases):
    indexed = {key: (criterion, fn) for key, criterion, fn in cases}
    members = {name for _, names in GROUPS for name in names}
    scored = [case for case in cases if case[0] not in members]
    for label, names in GROUPS:
        def grouped(counters, archive, names=names):
            failures = []
            for name in names:
                try:
                    indexed[name][1](counters, archive)
                except AssertionError as exc:
                    failures.append(str(exc) or "unexpected response")
            assert not failures, " | ".join(failures)
        scored.append((label, " ".join(indexed[name][0] for name in names), grouped))
    return scored


CASES = group_cases(CASES)
