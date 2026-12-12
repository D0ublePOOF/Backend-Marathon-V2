"""Resolve historical flags through both HTTP gateways."""

from sample import bucket

CASES = []
VALUES = {
    "name": "blue",
    "off": False,
    "zero": 0,
    "empty": "",
    "emptyMap": {},
    "emptyList": [],
    "items": [None, False, {"a/b": "row"}],
    "scalar": 4.5,
    "on": True,
    "arr": [2, 3],
    "paths": {
        "a/b": "slash",
        "m~n": "tilde",
        "~1": "literal",
        "": {"v": "empty key"},
        "00": False,
        "-": "-",
        "pair/~": 0,
        " spaced ": "",
        "旅/程": "城市",
    },
}
CONFIG = {
    "global": VALUES,
    "environments": {"prod": {"scope": {"winner": "env", "station": "env"}}},
    "applications": {"kiosk": {"scope": {"winner": "app"}}},
}


def registered(key, criterion, setup):
    def case(service):
        setup(service, "flag/" + key)

    case.__name__ = "flag_" + key
    case.__doc__ = criterion
    CASES.append(case)


def send(s, t, op, **d):
    v, station = d.pop("version", "v3"), d.pop("station", 0)
    return s.send(op, dict(tenant=t, **d), v, station)


def ok(s, t, op, **d):
    status, body = send(s, t, op, **d)
    assert status == 200, f"{op}: expected HTTP 200, got {status}, {body}"
    return body


def publish(s, t, doc=CONFIG, expect=0, salt="cohort-f", weight=10000):
    return ok(
        s, t, "publish", request=f"release/{expect}", expect=expect, config=doc, salt=salt, weight=weight
    )


def seed(s, t):
    ok(s, t, "open")
    publish(s, t)


def read_fixture(service):
    # Every caller only reads this published generation.
    name = "flag/static-archive"
    if not getattr(service, "flag_archive_ready", False):
        seed(service, name)
        service.flag_archive_ready = True
    return name


def q(path="/name", kind="string", fallback="old", id="cell", **extra):
    return dict(id=id, path=path, kind=kind, fallback=fallback, **extra)


def packet(**fields):
    return dict(
        {
            "subject": "visitor",
            "environment": "prod",
            "application": "kiosk",
            "target": 1,
            "queries": [q()],
        },
        **fields,
    )


def answer(s, t, row, context=None):
    request = packet(queries=[row])
    if context is not None:
        request["context"] = context
    return ok(s, t, "flagReview", **request)["results"]


def value_case(key, criterion, row, reason, value):
    def run(s, t):
        t = read_fixture(s)
        assert answer(s, t, row) == [{"id": row["id"], "reason": reason, "value": value}]

    registered(key, criterion, run)


value_case(
    "escaped_slash", "路径中的 ~1 表示键名里的斜杠，按对象原始键取值。", q("/paths/a~1b"), "VALUE", "slash"
)
value_case(
    "escaped_tilde", "~0 表示普通波浪号，可用它定位包含 ~ 的键。", q("/paths/m~0n"), "VALUE", "tilde"
)
value_case(
    "decode_once", "~01 解码一次得到字面键 ~1，不能再解释为斜杠。", q("/paths/~01"), "VALUE", "literal"
)
value_case(
    "empty_token",
    "路径中间的两个斜杠表示对象的空字符串键，不能跳过。",
    q("/paths//v"),
    "VALUE",
    "empty key",
)
value_case(
    "object_digit",
    "对象中的 00 是原样的键，不按数组下标解析；值为 false 仍返回 VALUE。",
    q("/paths/00", "boolean", True),
    "VALUE",
    False,
)
value_case(
    "array_leading_zero",
    "数组下标不允许前导零，/items/02 返回 MISSING 和指定 fallback。",
    q("/items/02", "object", {"absent": True}),
    "MISSING",
    {"absent": True},
)
value_case(
    "array_element",
    "先取数组元素再解码嵌套对象的转义键，可连续跨越数组与对象。",
    q("/items/2/a~1b"),
    "VALUE",
    "row",
)
value_case(
    "both_escapes",
    "同一个键可同时含斜杠和波浪号；转义之后取得的数值 0 仍是 VALUE。",
    q("/paths/pair~1~0", "number", 5),
    "VALUE",
    0,
)
value_case(
    "unicode_pointer",
    "含非 ASCII 字符的键按原文匹配，只处理 ~0 和 ~1，返回对应客户配置。",
    q("/paths/旅~1程"),
    "VALUE",
    "城市",
)
value_case(
    "whitespace_key",
    "键首尾空格保留；字段为空字符串时应返回空串和 VALUE。",
    q("/paths/ spaced "),
    "VALUE",
    "",
)
value_case(
    "null_array_member",
    "数组中的 null 是存在的值；请求 null 类型时返回 VALUE 和 null。",
    q("/items/0", "null", None),
    "VALUE",
    None,
)
value_case(
    "boolean_false",
    "配置显式设为 false 时返回 VALUE/false；调用方给的 true 仅在取值失败时使用。",
    q("/off", "boolean", True),
    "VALUE",
    False,
)
value_case(
    "zero_integer",
    "已配置整数零时按 integer 原样返回，即使调用方的 fallback 是非零值。",
    q("/zero", "integer", 9),
    "VALUE",
    0,
)
value_case(
    "empty_string",
    "空字符串符合 string 类型，不能使用调用方提供的非空默认值覆盖它。",
    q("/empty"),
    "VALUE",
    "",
)
value_case(
    "empty_object",
    "配置中的空对象仍符合 object 类型，返回空对象和 VALUE。",
    q("/emptyMap", "object", {"old": 1}),
    "VALUE",
    {},
)
value_case(
    "empty_array",
    "空数组符合 array 类型，保留空数组而非改用默认列表。",
    q("/emptyList", "array", [9]),
    "VALUE",
    [],
)
value_case(
    "bool_not_integer",
    "布尔值独立于整数，integer 查询遇到 true 返回 TYPE 和整数默认值。",
    q("/on", "integer", 7),
    "TYPE",
    7,
)
value_case(
    "decimal_not_integer",
    "非整数字段按 integer 查询返回 TYPE，保留调用方的整数默认值。",
    q("/scalar", "integer", 8),
    "TYPE",
    8,
)
value_case(
    "array_not_object",
    "数组不是 object；以 object 读取数组返回 TYPE 和对象默认值。",
    q("/arr", "object", {"err": 1}),
    "TYPE",
    {"err": 1},
)
value_case(
    "null_not_string",
    "现有 null 按 string 查询返回 TYPE；这与没有该字段时的 MISSING 是不同原因。",
    q("/items/0"),
    "TYPE",
    "old",
)
value_case(
    "app_overlay",
    "按系统默认、全局、环境、应用的顺序解析；同键同时有环境值与应用值时读取应用层。",
    q("/scope/winner"),
    "VALUE",
    "app",
)
value_case(
    "raw_request_id",
    "批内查询 ID 逐字符返回，保留首尾空白、前导零和不同 Unicode 写法。",
    q(id=" 000é "),
    "VALUE",
    "blue",
)


def conditioned(key, criterion, context, op, path, operand, reason):
    rule = {"op": op, "path": path}
    if op != "exists":
        rule["value"] = operand
    row = q(when=rule)

    def run(s, t):
        t = read_fixture(s)
        assert answer(s, t, row, context) == [
            dict(id="cell", reason=reason, value="blue" if reason == "VALUE" else "old")
        ]

    registered(key, criterion, run)


conditioned(
    "exists_null",
    "exists 根据字段是否存在判断，显式 null 仍满足条件。",
    {"x": None},
    "exists",
    "/x",
    None,
    "VALUE",
)
conditioned(
    "exists_false",
    "存在条件可指向嵌套数组中的 false，不能用真假值代替存在性。",
    {"x": [False]},
    "exists",
    "/x/0",
    None,
    "VALUE",
)
conditioned(
    "equals_keyorder",
    "eq 比较 JSON 对象时忽略属性顺序，递归比较所有成员。",
    {"x": {"a": 1, "b": [2]}},
    "eq",
    "/x",
    {"b": [2], "a": 1},
    "VALUE",
)
conditioned(
    "equals_type",
    "eq 不把文本数字与整数当成相等；条件不满足返回 CONTEXT。",
    {"x": "2"},
    "eq",
    "/x",
    2,
    "CONTEXT",
)
conditioned(
    "oneof_structural",
    "oneOf 可以匹配列表里的结构化对象；对象键顺序不影响比较。",
    {"x": {"k": 1}},
    "oneOf",
    "/x",
    ["1", {"k": 1}],
    "VALUE",
)
conditioned(
    "oneof_false",
    "oneOf 判断布尔成员时不把 0 当成 false，列表里有 false 时应命中。",
    {"x": False},
    "oneOf",
    "/x",
    [0, False],
    "VALUE",
)
conditioned(
    "prefix_text",
    "prefix 区分大小写并按 Unicode 原文取前缀，中文前缀也能匹配。",
    {"x": "晨间/南区"},
    "prefix",
    "/x",
    "晨间",
    "VALUE",
)
conditioned(
    "prefix_empty",
    "字符串允许空前缀，包含空串在内的任一字符串都满足这个条件。",
    {"x": "kiosk"},
    "prefix",
    "/x",
    "",
    "VALUE",
)
conditioned(
    "contains_structural",
    "contains 只在数组中查成员，支持按 JSON 值匹配数组内的对象。",
    {"x": [{"a": 1}, 2]},
    "contains",
    "/x",
    {"a": 1},
    "VALUE",
)
conditioned(
    "contains_scalar",
    "对普通字符串做 contains 不匹配，即使整串恰好等于目标字符串。",
    {"x": "door"},
    "contains",
    "/x",
    "door",
    "CONTEXT",
)
conditioned(
    "gte_decimal", "gte 按数值大小比较，实际小数大于阈值时满足条件。", {"x": 4.5}, "gte", "/x", 4, "VALUE"
)
conditioned(
    "gte_strict_type",
    "gte 不把文本形式的数字转换成数值，类型不符返回 CONTEXT。",
    {"x": "5"},
    "gte",
    "/x",
    5,
    "CONTEXT",
)
conditioned(
    "escaped_condition",
    "条件路径与取值路径使用同一套转义规则，可检查上下文里带斜杠的字段。",
    {"a/b": {"tag": "yes"}},
    "eq",
    "/a~1b/tag",
    "yes",
    "VALUE",
)


def invalid(key, criterion, fields):
    def run(s, t):
        seed(s, t)
        body = packet(request="hold", **fields)
        assert send(s, t, "flagFreeze", **body) == (422, {"error": "flag_packet"})
        assert send(s, t, "flagReceipt", request="hold") == (404, {"error": "flag_receipt"})

    registered(key, criterion, run)


invalid(
    "empty_queries", "一张复核单至少有一个查询；空批返回 422 flag_packet，不占用封存票号。", {"queries": []}
)
invalid(
    "batch_ceiling",
    "每批最多三十二项查询，超限整批拒绝，不做部分登记。",
    {"queries": [q(id=str(n)) for n in range(33)]},
)
invalid(
    "duplicate_ids",
    "同一批内查询 ID 须唯一，重复者即使路径不同也整批返回 422 flag_packet。",
    {"queries": [q(), q("/off", id="cell")]},
)
invalid(
    "missing_id", "批内 ID 不能是纯空格，也不能缺失；非法时报 422 flag_packet。", {"queries": [q(id=" ")]}
)
invalid(
    "id_bytes",
    "查询 ID、工单、客户、环境和应用标识最多 192 个 UTF-8 字节，超限返回 422 flag_packet。",
    {"queries": [q(id="研" * 65)]},
)
invalid(
    "unknown_kind",
    "kind 只能是 string、boolean、number、integer、object、array、null，其他名称返回 422。",
    {"queries": [q(kind="text")]},
)
invalid(
    "fallback_kind",
    "fallback 必须符合本项声明的类型，不能用 true 充当 integer 默认值。",
    {"queries": [q(kind="integer", fallback=True)]},
)
invalid(
    "fallback_required",
    "每一项都要显式给出 fallback；读取成功的字段也不能省略。",
    {"queries": [{"id": "a", "path": "/name", "kind": "string"}]},
)
invalid(
    "extra_query_member",
    "查询成员只允许 id、path、kind、fallback 和可选 when，出现其他字段整批返回 422。",
    {"queries": [q(priority=2)]},
)
invalid(
    "pointer_not_slash",
    "非空路径必须用 / 开头。文点分隔符和 # 形式的 URI 片段都不另行解释。",
    {"queries": [q("#/name")]},
)
invalid(
    "pointer_bad_escape",
    "路径中 ~ 后只能跟 0 或 1，其他转义或末尾单独的 ~ 都返回 422 flag_packet。",
    {"queries": [q("/paths/a~2")]},
)
invalid("context_object", "context 缺省时按空对象处理，显式传数组时返回 422 flag_packet。", {"context": []})
invalid(
    "query_generation",
    "目标历史代数使用非负安全 JSON 整数。字符串形式返回 422 flag_packet。",
    {"target": "1"},
)
invalid(
    "unknown_operator",
    "条件只支持 eq、exists、oneOf、prefix、contains、gte。未知操作返回 422 flag_packet。",
    {"queries": [q(when={"op": "maybe", "path": ""})]},
)
invalid(
    "exists_shape",
    "exists 只需要 op 和 path，多传 value 也返回 422 flag_packet。",
    {"queries": [q(when={"op": "exists", "path": "", "value": False})]},
)
invalid(
    "oneof_operand",
    "oneOf 的候选值必须是数组，传入单个对象返回 422 flag_packet。",
    {"queries": [q(when={"op": "oneOf", "path": "", "value": {"a": 1}})]},
)
invalid(
    "prefix_operand",
    "prefix 需要字符串前缀，数值前缀返回 422 flag_packet。",
    {"queries": [q(when={"op": "prefix", "path": "", "value": 4})]},
)
invalid(
    "gte_operand",
    "gte 的阈值必须是 JSON 数字，布尔值和文本数字均返回 422 flag_packet。",
    {"queries": [q(when={"op": "gte", "path": "", "value": True})]},
)


def history(key, criterion):
    def decorate(fn):
        def run(s, t):
            seed(s, t)
            fn(s, t)

        registered(key, criterion, run)
        return fn

    return decorate


@history("history_not_head", "target 指向历史代数时读取该代的发布内容，后来发布的新颜色不进入旧代。")
def history_not_head(s, t):
    publish(s, t, {"global": {"name": "new"}}, expect=1)
    result = ok(s, t, "flagReview", station=1, **packet())
    assert (result["generation"], result["results"][0]["value"]) == (1, "blue")


@history("missing_generation", "未登记的历史代数返回 404 unknown_generation，不得回退到当前发布代数。")
def missing_generation(s, t):
    assert send(s, t, "flagReview", **packet(target=19)) == (404, {"error": "unknown_generation"})


@history(
    "bucket_evidence", "评估回执带原客户、按历史盐和 UTF-8 字节算出的桶号、命中的 release 和 generation。"
)
def bucket_evidence(s, t):
    subject = " 花店/🙂 "
    result = ok(s, t, "flagReview", **packet(subject=subject))
    assert (result["subject"], result["bucket"], result["generation"], result["release"]) == (
        subject,
        bucket("cohort-f", subject),
        1,
        1,
    )


@history(
    "reason_precedence",
    "当上下文不满足且配置也不存在时，先返回 CONTEXT 和本项默认值。空路径可引用整个上下文。",
)
def reason_precedence(s, t):
    context = {"city": "N"}
    row = q("/unknown", when={"op": "eq", "path": "", "value": context})
    assert answer(s, t, row, context) == [dict(id="cell", reason="MISSING", value="old")]
    row["when"]["value"] = {"city": "S"}
    assert answer(s, t, row, context) == [dict(id="cell", reason="CONTEXT", value="old")]
    root = q("", "object", {})
    root["when"] = {"op": "oneOf", "path": "/city", "value": ["N"]}
    assert answer(s, t, root, context)[0]["value"].get("name") == "blue"


@history(
    "compare_values",
    "flagCompare 各自按 source 和 target 的历史内容复核，changed 按请求顺序列出确实变化的查询 ID。",
)
def compare_values(s, t):
    publish(s, t, {"global": {"name": "green", "off": True}}, expect=1)
    out = ok(
        s,
        t,
        "flagCompare",
        **packet(source=1, target=2, queries=[q(id="B"), q("/off", "boolean", False, "A")]),
    )
    assert out["changed"] == ["B", "A"]
    assert [x["value"] for x in out["before"]["results"]] == ["blue", False]
    assert [x["value"] for x in out["after"]["results"]] == ["green", True]


@history("compare_reason", "默认值与原值相等也要比较原因；从 VALUE 变为 MISSING 时该查询进入 changed。")
def compare_reason(s, t):
    publish(s, t, {}, expect=1)
    out = ok(s, t, "flagCompare", **packet(source=1, target=2, queries=[q(fallback="blue")]))
    assert out["changed"] == ["cell"] and [out[x]["results"][0]["value"] for x in ("before", "after")] == [
        "blue",
        "blue",
    ]


@history(
    "compare_unchanged",
    "两代发布的值和原因都相同，即使 release 或 generation 改变也不列入 changed；两边仍带各自代数。",
)
def compare_unchanged(s, t):
    publish(s, t, CONFIG, expect=1)
    out = ok(s, t, "flagCompare", **packet(source=1, target=2))
    assert (out["before"]["generation"], out["after"]["generation"], out["changed"]) == (1, 2, [])


@history(
    "receipt_after_publish",
    "封存固定 target、客户、上下文和有序查询；发布新版本后重送仍取首次结果，也不新增发布代数。",
)
def receipt_after_publish(s, t):
    body = packet(request="run")
    before = ok(s, t, "flagFreeze", **body)
    publish(s, t, {"global": {"name": "later"}}, expect=1)
    assert ok(s, t, "flagFreeze", station=1, **body) == before
    assert ok(s, t, "plan")["generation"] == 2


@history(
    "different_context_conflict",
    "同一封存工单如果更换上下文，返回 409 flag_conflict，即使两次最终命中同一个值。",
)
def different_context_conflict(s, t):
    ok(s, t, "flagFreeze", **packet(request="run", context={"city": "X"}))
    assert send(s, t, "flagFreeze", **packet(request="run", context={"city": "Y"})) == (
        409,
        {"error": "flag_conflict"},
    )


@history(
    "reordered_queries_conflict",
    "已封存的一批查询调换顺序属于不同业务内容，同工单重送返回 409 flag_conflict。",
)
def reordered_queries_conflict(s, t):
    qs = [q(id="1"), q(id="2")]
    ok(s, t, "flagFreeze", **packet(request="same", queries=qs))
    assert send(s, t, "flagFreeze", **packet(request="same", queries=qs[::-1])) == (
        409,
        {"error": "flag_conflict"},
    )


@history(
    "scoped_receipt", "按商户及工单原文查询封存回执。另一租户使用同号以前查询应返回 404 flag_receipt。"
)
def scoped_receipt(s, t):
    seed(s, t + "b")
    old = ok(s, t, "flagFreeze", **packet(request="000F"))
    assert send(s, t + "b", "flagReceipt", request="000F") == (404, {"error": "flag_receipt"})
    assert ok(s, t, "flagReceipt", request="000F", station=1) == old


@history(
    "old_console",
    "v1 能用 namespace/user/stage/service/rewind/ticket 制单，v2 用 project/change_id 跨柜台查回同一未修剪的工单。",
)
def old_console(s, t):
    body = {
        "namespace": t,
        "user": " 人 ",
        "stage": "prod",
        "service": "kiosk",
        "rewind": 1,
        "ticket": " 01 ",
        "queries": [q()],
    }
    status, old = s.send("flagFreeze", body, "v1")
    assert status == 200 and old["request"] == " 01 "
    assert s.send("flagReceipt", {"project": t, "change_id": " 01 "}, "v2", 1) == (200, old)


@history(
    "two_writers",
    "两柜台同时持同一封存工单提交不同查询范围，只能有一个 200 和一个 409；重启后仍可查询胜出的回执。",
)
def two_writers(s, t):
    calls = [
        ("flagFreeze", {"tenant": t, **packet(request="008", queries=[q(id=key)])}, "v3", i)
        for i, key in enumerate(("a", "b"))
    ]
    replies = s.simultaneous(calls)
    assert sorted(code for code, _ in replies) == [200, 409]
    s.restart(1)
    assert ok(s, t, "flagReceipt", request="008", station=1) == next(
        body for code, body in replies if code == 200
    )

# Scenarios in the same row share one scoring outcome. Each original input still runs.
GROUPS = (
    ('pointer_escape', ('escaped_slash', 'escaped_tilde', 'decode_once', 'both_escapes')),
    ('pointer_tokens', ('empty_token', 'unicode_pointer', 'whitespace_key')),
    ('pointer_container', ('object_digit', 'array_leading_zero', 'array_element')),
    ('configured_empty', ('null_array_member', 'boolean_false', 'zero_integer', 'empty_string', 'empty_object', 'empty_array')),
    ('type_fallback', ('bool_not_integer', 'decimal_not_integer', 'array_not_object', 'null_not_string')),
    ('existence', ('exists_null', 'exists_false')),
    ('structural_equality', ('equals_keyorder', 'equals_type')),
    ('oneof_membership', ('oneof_structural', 'oneof_false')),
    ('string_conditions', ('prefix_text', 'prefix_empty')),
    ('array_membership', ('contains_structural', 'contains_scalar')),
    ('numeric_condition', ('gte_decimal', 'gte_strict_type')),
    ('batch_size', ('empty_queries', 'batch_ceiling')),
    ('query_ids', ('duplicate_ids', 'missing_id', 'id_bytes')),
    ('query_kind_and_fallback', ('unknown_kind', 'fallback_kind', 'fallback_required')),
    ('malformed_query', ('extra_query_member', 'pointer_not_slash', 'pointer_bad_escape')),
    ('condition_operator', ('unknown_operator', 'exists_shape', 'oneof_operand', 'prefix_operand', 'gte_operand')),
)


def group_cases(cases):
    indexed = {case.__name__.removeprefix("flag_"): case for case in cases}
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
        grouped.__name__ = "flag_" + label
        scored.append(grouped)
    return scored


CASES = group_cases(CASES)
