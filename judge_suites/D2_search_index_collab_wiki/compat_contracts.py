import contextlib
import json
import random
import sqlite3
import subprocess
import urllib.parse
from pathlib import Path
import pytest
from race import burst
from transport import service


@pytest.fixture(scope="session", autouse=True)
def linked():
    subprocess.run(["node", "tools/build.js"], check=True, timeout=14)


@pytest.fixture(scope="session")
def desks_session(tmp_path_factory, linked):
    dbfile = str(tmp_path_factory.mktemp("press") / "press.db")

    def start(**env):
        return service(["node", "gateway/server.js"], WIKI_DB=dbfile, **env)

    with start() as first, start() as second:
        yield dbfile, first, second, start


@pytest.fixture
def desks(desks_session):
    dbfile, first, second, start = desks_session
    with contextlib.closing(sqlite3.connect(dbfile, timeout=3)) as db, db:
        tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        for (table,) in tables.fetchall():
            quoted = table.replace('"', '""')
            db.execute(f'DELETE FROM "{quoted}"')
    yield first, second, start


@pytest.fixture
def archive_file(desks_session):
    return desks_session[0]


def post(api, text="", base=0, doc="front", action="replace", **fields):
    return api("POST", "/write/desk", dict(doc=doc, base=base, text=text, action=action, **fields))


def find(api, term):
    return api("GET", "/search?" + urllib.parse.urlencode({"word": term}))[1]


def test_supplementary_phone_range(desks):
    a, b, _ = desks
    post(a, "北😀 city news")
    status, result = post(b, "market", base=1, action="cut", begin=4, end=8)
    assert (status, result.get("body")) == (200, "北😀 market news")
    assert post(a, "x", base=2, action="cut", begin=2, end=3)[0] == 422


def verify_native_hit_offsets(desks):
    a, b, _ = desks
    post(a, "🙂 Café NORD 北 市")
    entry, = find(b, "nord")
    assert (entry["start"], entry["stop"], entry["match"]) == (11, 15, "NORD")



def test_historical_heads_do_not_hit(desks):
    a, b, _ = desks
    post(a, "red report")
    post(b, "blue", base=1)
    assert find(a, "red") == []
    assert [v["body"] for v in a("GET", "/history/front")[1]] == ["red report", "blue"]


def test_archived_import_respects_observed_edition(desks):
    a, b, _ = desks
    post(a, "approved")
    result = b("POST", "/write/archive", dict(record="front", revision=0, command="replace", content="late copy"))
    assert result[0] == 409
    assert find(b, "approved")[0]["rev"] == 1


def test_seeded_native_concordance(desks):
    a, b, _ = desks
    verify_native_hit_offsets(desks)
    rng = random.Random(6112)
    for i in range(32):
        lead = ''.join(rng.choices(["中", "🙂", "à", "文", "🍐"], k=8)) + " "
        token = f"Wire{i}"
        post(a, lead + token, doc=f"doc{i}")
        hit, = find(b, token)
        assert (hit["start"], hit["match"]) == (len(lead.encode()), token)


def test_restored_tape_after_process_restart(desks):
    a, b, reopen = desks
    post(a, "old")
    post(b, base=1, action="retire")
    assert find(a, "old") == []
    post(a, "北 new", base=2)
    with reopen() as desk:
        assert find(desk, "new")[0]["match"] == "new"
        assert [r["rev"] for r in desk("GET", "/history/front")[1]] == [1, 2, 3]


def test_cross_process_parallel_edition(desks):
    a, b, _ = desks
    post(a, "source")
    replies = burst([lambda i=i, desk=d: post(desk, f"copy{i}", base=1)[0]
                     for i, d in enumerate([a, b] * 5)])
    assert sorted(replies) == [200] + [409] * 9
    assert len(a("GET", "/history/front")[1]) == 2


def test_mixed_byte_and_scalar_desks(desks):
    a, b, _ = desks
    post(a, "北🙂 north")
    status, data = b("POST", "/write/wire", dict(slug="front", edition=1, op="cut", first=3, last=8, line="south"))
    assert (status, data.get("body")) == (200, "北🙂 south")
    assert a("POST", "/write/scanner", dict(folio="front", issue=2, job="cut", offset=1, limit=3, copy="X"))[0] == 422
    assert find(a, "north") == [] and find(a, "south")[0]["match"] == "south"
    verify_unicode_edit_and_search_roundtrip(desks)

def test_stale_replace_is_rejected_after_many_editions(desks):
    a, b, _ = desks
    post(a, "edition zero", doc="ledger")
    for revision in range(1, 8):
        assert post(a, f"edition {revision}", doc="ledger", base=revision, action="replace")[0] == 200
    status, result = post(b, "late overwrite", doc="ledger", base=1, action="replace")
    assert status == 409 and result["error"] == "superseded"
    assert find(a, "overwrite") == []
    assert [row["body"] for row in a("GET", "/history/ledger")[1]][-1] == "edition 7"

def verify_unicode_edit_and_search_roundtrip(desks):
    a, _, _ = desks
    status, result = post(a, "overlay 🙂 draft", doc="overlay", base=0)
    assert status == 201, result
    status, result = post(a, "final", doc="overlay", base=1,
                          action="cut", begin=8, end=10)
    assert status == 200 and result["body"] == "overlay final draft"
    hit, = find(a, "final")
    assert hit["id"] == "overlay"

def test_every_registered_desk_format_is_routable(desks):
    api, _, _ = desks
    fixtures = Path(__file__).with_name("desk_contracts.json")
    formats = json.loads(fixtures.read_text(encoding="utf-8"))
    for index, (name, profile) in enumerate(formats.items()):
        fields = profile["fields"]
        unit = profile["unit"]
        prefix = "北😀 left "
        if unit == "byte":
            start = len(prefix.encode("utf-8"))
        elif unit == "utf16":
            start = len(prefix.encode("utf-16-le")) // 2
        else:
            start = len(prefix)
        token = f"wire{index}"
        packet = {
            fields["id"]: f"batch-{index}",
            fields["rev"]: 0,
            fields["text"]: prefix + "marker right",
            fields["mode"]: "replace",
        }
        status, result = api("POST", f"/write/{name}", packet)
        assert status == 201 and result["rev"] == 1, (name, status, result)
        edit = {
            fields["id"]: f"batch-{index}",
            fields["rev"]: 1,
            fields["text"]: token,
            fields["from"]: start,
            fields["until"]: start + 6,
            fields["mode"]: "cut",
        }
        status, result = api("POST", f"/write/{name}", edit)
        assert status == 200 and result["body"] == prefix + token + " right", (name, status, result)
        hit, = find(api, token)
        assert hit["start"] == len(prefix.encode("utf-8"))
        assert hit["match"] == token



def recovery(api, ticket, doc="front", rev=1, desk="desk"):
    fields = {"desk": ("doc", "base"), "wire": ("slug", "edition"),
              "scanner": ("folio", "issue")}
    ident, version = fields[desk]
    return api("POST", f"/index/plan/{desk}", {"ticket": ticket, ident: doc, version: rev})


def finish(api, ticket):
    return api("POST", "/index/finish/" + urllib.parse.quote(ticket), {})


def test_index_handoff_cannot_reopen_previous_edition(desks):
    a, b, restart = desks
    assert post(a, "北😀 foobar")[0] == 201
    ticket = {"ticket": "after-hours", "doc": "front", "rev": 1,
              "coordinates": "octets", "state": "pending"}
    assert recovery(a, "after-hours", desk="scanner") == (201, ticket)
    assert post(b, "final🙂 blue", base=1)[0] == 200
    ticket["state"] = "superseded"
    with restart() as resumed:
        assert finish(resumed, "after-hours") == (200, ticket)
        assert finish(a, "after-hours") == (200, ticket)
        assert find(b, "foobar") == []
        entry, = find(b, "blue")
        assert (entry["start"], entry["match"]) == (10, "blue")
        assert resumed("GET", "/index/state/front")[1] == {"rev": 2, "indexed": 2, "retired": False}


def test_legacy_replay_and_concurrent_finish_share_ticket(desks):
    a, b, _ = desks
    assert post(a, "🧭 東 north")[0] == 201
    status, pending = recovery(a, "票-26", desk="desk")
    assert status == 201 and pending["coordinates"] == "characters"
    assert recovery(b, "票-26", desk="scanner") == (200, pending)
    replies = burst([lambda: finish(a, "票-26"), lambda: finish(b, "票-26")])
    assert replies == [(200, {**pending, "state": "published"})] * 2
    hit, = find(b, "north")
    assert (hit["start"], hit["stop"], hit["match"]) == (9, 14, "north")


def test_old_retirement_handoff_cannot_clear_republished_copy(desks):
    a, b, _ = desks
    assert post(a, "withdraw")[0] == 201
    assert post(b, base=1, action="retire")[0] == 200
    assert recovery(a, "withdrawn", rev=2)[0] == 201
    assert recovery(b, "retired", rev=2)[0] == 201
    assert finish(a, "withdrawn")[1]["state"] == "published"
    assert a("GET", "/index/state/front")[1] == {"rev": 2, "indexed": 2, "retired": True}
    assert post(a, "刊🙂 issued", base=2)[0] == 200
    assert finish(b, "retired")[1]["state"] == "superseded"
    hit, = find(a, "issued")
    assert (hit["start"], hit["match"]) == (8, "issued")


def test_unicode_boundary_and_ticket_recovery_after_reopen(desks):
    a, b, restart = desks
    assert post(a, "pending")[0] == 201
    assert post(b, "damaged\ud800", base=1)[0] == 422
    assert post(b, "北😀 clear", base=1)[0] == 200
    status, pending = recovery(a, "replay-crash", rev=2, desk="scanner")
    assert status == 201 and pending["coordinates"] == "octets"
    with restart() as resumed:
        assert finish(resumed, "replay-crash") == (200, {**pending, "state": "published"})
        hit, = find(resumed, "clear")
        assert (hit["start"], hit["stop"], hit["match"]) == (8, 13, "clear")
        assert [row["rev"] for row in resumed("GET", "/history/front")[1]] == [1, 2]



def test_native_process_upgrade_failure_keeps_work_pending(desks, tmp_path):
    a, b, start = desks
    assert post(a, "📰 headline")[0] == 201
    status, pending = recovery(a, "failed-binary", desk="desk")
    assert status == 201
    unavailable = str(tmp_path / "folio-unavailable.exe")
    with start(WIKI_INDEXER=unavailable) as upgrade:
        assert finish(upgrade, "failed-binary") == (503, {"error": "indexer", **pending})
    assert recovery(b, "failed-binary", desk="scanner") == (200, pending)
    assert finish(b, "failed-binary") == (200, {**pending, "state": "published"})
    hit, = find(a, "headline")
    assert (hit["start"], hit["rev"], hit["match"]) == (5, 1, "headline")



def repair_plan(api, ticket, rows, desk="desk"):
    keys = {"desk": ("doc", "base"), "scanner": ("folio", "issue"), "wire": ("slug", "edition")}
    doc, rev = keys[desk]
    packet = {"ticket": ticket, "rows": [{doc: name, rev: version} for name, version in rows]}
    return api("POST", f"/repair/plan/{desk}", packet)


def take_repair(api, ticket, worker, now=30, *, count=8, lease=6):
    path = "/repair/" + urllib.parse.quote(ticket) + "/take"
    return api("POST", path, {"worker": worker, "now": now, "count": count, "lease": lease})


def repair_rebuild(api, ticket, worker, now, rows):
    path = "/repair/" + urllib.parse.quote(ticket) + "/rebuild"
    return api("POST", path, {"worker": worker, "now": now,
                             "rows": [{"doc": row["doc"], "receipt": row["receipt"]} for row in rows]})


def repair_status(api, ticket, suffix=""):
    return api("GET", "/repair/" + urllib.parse.quote(ticket) + suffix)


def test_repair_manifest_retains_replay_identity_and_original_pagination(desks):
    a, b, restart = desks
    docs  = ["晚刊", "abacus", "📰", "é"]
    for doc in docs:
        assert post(a, "ready", doc=doc)[0] == 201
    assert post(b, "next", doc="晚刊", base=1)[0] == 200
    authored = [(doc, 1) for doc in docs]
    assert repair_plan(a, "night-key", authored, "scanner")[0] == 201
    with restart() as resumed:
        first, roundtrip = repair_plan(b, "night-key", authored[::-1], "wire")
        assert first == 200 and roundtrip["coordinates"] == "octets"
        assert [row["doc"] for row in roundtrip["rows"]] == docs
        assert repair_plan(b, "night-key", [("晚刊", 2)] + authored[1:]) == (
            409, {"error": "batch", "ticket": "night-key"})
        status, page = repair_status(resumed, "night-key", "?offset=1&limit=2")
        assert status == 200 and page["next"] == 3
        assert [row["doc"] for row in page["rows"]] == docs[1:3]
        assert page["counts"] == {"queued": 4, "leased": 0, "published": 0, "superseded": 0}


def test_parallel_repair_window_reclaims_equal_deadline_and_rejects_old_redelivery(desks):
    a, b, _ = desks
    docs = [f"article-{i}" for i in range(6)]
    for doc in docs:
        assert post(a, "🙂 regional", doc=doc)[0] == 201
    assert repair_plan(a, "day", [(doc, 1) for doc in docs], "scanner")[0] == 201
    windows = burst([lambda: take_repair(a, "day", "team", count=3),
                     lambda: take_repair(b, "day", "partner", count=3)])
    assert [status for status, _ in windows] == [200, 200]
    assert sorted(row["doc"] for _, window in windows for row in window["rows"]) == docs
    assert take_repair(a, "day", "team", now=35)[1]["rows"] == []
    former = windows[0][1]["rows"]
    status, new = take_repair(b, "day", "team", now=36)
    assert status == 200 and len(new["rows"]) == 6
    newer = {row["doc"]: row for row in new["rows"]}
    for old in former:
        assert newer[old["doc"]]["receipt"] != old["receipt"]
        assert newer[old["doc"]]["attempt"] == 2
    assert repair_rebuild(a, "day", "team", 37, former) == (409, {"error": "lease", "doc": former[0]["doc"]})
    assert repair_rebuild(b, "day", "team", 38, new["rows"])[0] == 200
    assert repair_status(a, "day")[1]["counts"]["published"] == 6


def test_batch_preflight_rolls_back_all_and_keeps_late_editions_searchable(desks):
    a, b, restart = desks
    assert post(a, "🙂 early", doc="news")[0] == 201
    assert post(a, "北 late", doc="features")[0] == 201
    assert repair_plan(a, "paper", [("news", 1), ("features", 1)])[0] == 201
    rows = take_repair(a, "paper", "reporter", lease=24)[1]["rows"]
    assert post(b, "📰 updated", doc="news", base=1)[0] == 200
    bad = [rows[0], {**rows[1], "receipt": "unrelated"}]
    assert repair_rebuild(b, "paper", "reporter", 31, bad) == (409, {"error": "lease", "doc": "features"})
    assert [row["state"] for row in repair_status(b, "paper")[1]["rows"]] == ["leased", "leased"]
    with restart() as resumed:
        expected = {"ticket": "paper", "rows": [{"doc": "news", "rev": 1, "state": "superseded"},
                                                   {"doc": "features", "rev": 1, "state": "published"}]}
        assert repair_rebuild(resumed, "paper", "reporter", 32, rows) == (200, expected)
        assert repair_rebuild(a, "paper", "reporter", 60, rows) == (200, expected)
        assert find(b, "early") == []
        hit, = find(b, "updated")
        assert (hit["start"], hit["match"], hit["rev"]) == (5, "updated", 2)
        hit, = find(a, "late")
        assert (hit["start"], hit["match"]) == (4, "late")


def editor_rank(api, query, **fields):
    return api("GET", "/editorial/rank?" + urllib.parse.urlencode({"q": query, **fields}))



def test_batch_waits_for_native_upgrade_repair_without_releasing_lease(desks, tmp_path):
    a, b, start = desks
    assert post(a, "🗞 coverage", doc="news")[0] == 201
    assert repair_plan(a, "upgrade", [("news", 1)], "scanner")[0] == 201
    rows = take_repair(b, "upgrade", "night", lease=20)[1]["rows"]
    with start(WIKI_INDEXER=str(tmp_path / "offline-indexer.exe")) as broken:
        assert repair_rebuild(broken, "upgrade", "night", 31, rows) == (503, {"error":"indexer"})
    assert repair_status(b,"upgrade")[1]["counts"]["leased"] == 1
    assert take_repair(a,"upgrade","backup",now=32)[1]["rows"] == []
    assert repair_rebuild(a,"upgrade","night",33,rows) == (
        200, {"ticket":"upgrade","rows":[{"doc":"news","rev":1,"state":"published"}]})
    assert [row["rev"] for row in find(b,"coverage")] == [1]

def editions(api, *texts, doc="front"):
    for i,text in enumerate(texts):
        status, result = post(api,text,base=i,doc=doc)
        assert status == (201 if i == 0 else 200), result


def anchor(api, *, doc="front", **request):
    return api("POST","/editorial/anchor/"+doc,request)


def mapped(desks, texts, at, expected, *, unit="scalar", bias="right", deleted=False, steps=None, doc="front"):
    a,b,_ = desks
    editions(a,*texts,doc=doc)
    status, result = anchor(b, doc=doc, **{"from":1,"to":len(texts),"at":at,"unit":unit,"bias":bias})
    assert status == 200, result
    assert (result["mapped"],result["deleted"],len(result["steps"])) == (expected,deleted,len(texts)-1)
    if steps is not None:
        assert [(s["start"],s["end"],s["after"],s["mapped"],s["deleted"]) for s in result["steps"]] == steps


def test_phone_appends_after_trailing_surrogate_pair(desks):
    """手机稿件末尾是表情。编辑在它后面零宽插入标点成功，另一工位读取最新历史也见到完整字符及新增标点。"""
    a,b,_=desks
    assert post(a,"今日🙂")[0] == 201
    status, row = post(a,"!",base=1,action="cut",begin=4,end=4)
    assert (status,row.get("body")) == (200,"今日🙂!")
    assert [r["body"] for r in b("GET","/history/front")[1]] == ["今日🙂","今日🙂!"]


def test_anchor_after_edit(desks):
    """替换前的批注保持原位，替换后的批注按长度差移动。两份独立稿件各自给出新位置。"""
    mapped(desks,["abcd","aXXcd"],3,4,steps=[(1,2,3,4,False)])
    mapped(desks,["abcd","abLONGd"],1,1,doc="second-case")


def test_anchor_insert_left(desks):
    """同一类纯插入位置，左偏端点留在原处，右偏端点跟在新增内容之后，二者都不算被删除。"""
    mapped(desks,["ab","aXYZb"],1,1,bias="left",steps=[(1,1,4,1,False)])
    mapped(desks,["ab","aXYZb"],1,4,steps=[(1,1,4,4,False)],doc="second-case")


def test_single_write_reuses_revision_after_indexer_failure(desks, tmp_path):
    """改稿在原生索引器故障时返回 503 且错误只含 indexer。原版历史和搜索仍在，另一工位可沿用同一基版重试并只产生一个新版。"""
    a,b,start=desks
    assert post(a,"before")[0] == 201
    with start(WIKI_INDEXER=str(tmp_path/"offline.exe")) as broken:
        assert post(broken,"after",base=1) == (503, {"error":"indexer"})
    assert [r["rev"] for r in b("GET","/history/front")[1]] == [1]
    assert [r["rev"] for r in find(b,"before")] == [1]
    assert post(b,"after",base=1)[0] == 200
    assert [r["rev"] for r in find(a,"after")] == [2]


def test_anchor_replace_start(desks):
    """替换已有文本时，左右端点分别映射到新左右端，端点即使选了相反偏向也不额外移动。"""
    mapped(desks,["aBCd","aX d"],1,1)
    mapped(desks,["aBCd","aXd"],3,2,bias="left",doc="second-case")


def test_one_bad_byte_position_preserves_valid_hits(desks, archive_file):
    """恢复归档时同一篇有一条坏词位，起点落进 UTF-8 字符。搜索跳过坏位置，但保留同稿正确命中和另一篇同词，返回各自真实字节位置。"""
    a,b,_=desks
    for doc, body in (("front","🙂 Coverage"),("wire","Coverage desk")):
        assert post(a,body,doc=doc)[0] == 201
    with contextlib.closing(sqlite3.connect(archive_file,timeout=3)) as db, db:
        db.execute("INSERT INTO term VALUES('front','coverage',1,5)")
    rows=find(b,"coverage")
    assert [(r["id"],r["start"],r["match"]) for r in rows] == [
        ("front",5,"Coverage"),("wire",0,"Coverage")
    ]


def test_anchor_inside_left(desks):
    """落在替换区间严格内部的批注记 deleted，并按左右偏向分别移到新左端或新右端。"""
    mapped(desks,["aBCDe","aXYe"],2,1,bias="left",deleted=True,steps=[(1,4,3,1,True)])
    mapped(desks,["aBCDe","aXYe"],3,3,deleted=True,doc="second-case")


def test_rank_skips_lagging_projection_until_single_ticket_finishes(desks, archive_file):
    """索引修订落后时相关性检索隐藏该稿，其余同词文稿仍能查到。单票重建当前版后恢复排名；随后撤稿，再次从排名消失。"""
    a,b,_=desks
    for doc in ("north","south"):
        assert post(a,"daily coverage",doc=doc)[0] == 201
    with contextlib.closing(sqlite3.connect(archive_file,timeout=3)) as db, db:
        db.execute("UPDATE index_stamp SET revision=0 WHERE doc='north'")
    assert [r["id"] for r in editor_rank(b,"coverage")[1]["rows"]] == ["south"]
    assert recovery(b,"one","north",1)[0] == 201
    assert finish(a,"one")[0] == 200
    found=editor_rank(b,"+body:cov*")[1]["rows"]
    assert {r["id"] for r in found} == {"north","south"}
    assert all(r["rev"]==1 and r["score"]>0 for r in found)
    assert post(a,base=1,doc="north",action="retire")[0] == 200
    assert [r["id"] for r in editor_rank(b,"coverage")[1]["rows"]] == ["south"]


def test_anchor_pure_delete(desks):
    """纯删除将区间内部压到同一位置。无论删去多少字，前缀、后缀仍保留。"""
    mapped(desks,["首一二三末","首末"],2,1,deleted=True,steps=[(1,4,1,1,True)])


def test_anchor_append_tail(desks):
    """可以在头尾零宽位置插入。右偏跟到新稿尾，左偏留在开头，即使新插入的是多字节字符。"""
    mapped(desks,["北","北🧾"],1,2)
    mapped(desks,["文","📰文"],0,0,unit="byte",bias="left",doc="second-case")


def test_editorial_rank_respects_stemming_and_query_limits(desks):
    """同一篇含换行的稿件，desk 按词干命中，press 按原词并截到第一行，archive 保留换行和截断标记。非法字段、未知桌台及超页长返回 422。"""
    a,b,_=desks
    body="🗞 reporters running\nsecond line"
    assert post(a,body,doc="morning")[0] == 201
    assert [r["id"] for r in editor_rank(b,"run",desk="desk")[1]["rows"]] == ["morning"]
    assert editor_rank(b,"run",desk="press")[1]["rows"] == []
    assert [r["id"] for r in editor_rank(b,"running",desk="press")[1]["rows"]] == ["morning"]
    assert editor_rank(b,"running",desk="unknown")[0] == 422
    assert editor_rank(b,"running",desk="braille",limit=9)[0] == 422
    assert editor_rank(b,"unsupported:running")[0] == 422
    for desk, expected in (("press",{"text":body.splitlines()[0],"truncated":True}),
                           ("archive",{"text":body,"truncated":False})):
        rows=editor_rank(b,"running",desk=desk)[1]["rows"]
        assert [(r["id"],r["rev"],r["excerpt"]) for r in rows] == [("morning",1,expected)]


def test_anchor_empty_document(desks):
    """从空稿发行有内容的版本，原先位置 0 按插入偏向移动。删空整篇时，原先内部的位置归零并带删除标记。"""
    mapped(desks,["","🌿稿"],0,2)
    mapped(desks,["报🌿稿",""],1,0,deleted=True,doc="second-case")


def test_index_ticket_conflict_reprints_original_final_state(desks):
    """单票由字节终端开、另一站结案。用同号换文稿或换版次，409 一律带原文稿、版次、已发布状态及首办坐标。重发原单仍给已发布回执。"""
    a,b,_=desks
    editions(a,"north edition","revised north",doc="north")
    assert post(b,"south edition",doc="south")[0] == 201
    status, original=recovery(a,"retained","north",2,"scanner")
    assert status==201 and original["coordinates"]=="octets"
    saved={**original,"state":"published"}
    assert finish(b,"retained") == (200,saved)
    for doc,rev in (("north",1),("south",1)):
        assert recovery(b,"retained",doc,rev,"wire") == (409,{"error":"ticket",**saved})
    assert recovery(b,"retained","north",2,"desk") == (200,saved)


def test_anchor_identical_edit(desks):
    """内容完全相同但版号不同也产生一步。前缀取到全文末尾，长度不变，批注原位保留。"""
    mapped(desks,["北🌿","北🌿"],1,1,steps=[(2,2,2,1,False)])


def test_anchor_repeated_prefix(desks):
    """前缀和后缀有多种匹配方式时先取最长前缀，再取未重叠的后缀。"""
    mapped(desks,["aaaa","aaa"],2,2,steps=[(3,4,3,2,False)])


def test_anchor_utf8_target(desks):
    """byte 输入和输出都是 UTF-8 字节位置，步记录仍用码点。前方 emoji 被汉字替换时，两者的长度不同。"""
    mapped(desks,["🧾A文","北A文"],5,4,unit="byte",steps=[(0,1,1,2,False)])


def test_anchor_utf16_target(desks):
    """utf16 输入和输出用码元数。替换为补充平面字符，后一位置随新代理对多移动一个码元。"""
    mapped(desks,["北Az","🧾Az"],2,3,unit="utf16",steps=[(0,1,1,2,False)])


def test_anchor_scalar_is_not_grapheme(desks):
    """scalar 按 Unicode 码点计数。组合重音符是独立位置，字符串不做规范化。"""
    mapped(desks,["cafe\u0301 Z","café Z"],4,4,bias="right",deleted=True)


def test_anchor_sticky_deletion(desks):
    """早先一步删除了批注所在字符，后来又插入相同文字，整个结果仍记 deleted=true，各步保留自己的标记。"""
    mapped(desks,["abcde","ae","abcde"],2,4,deleted=True,steps=[(1,4,1,1,True),(1,1,4,4,False)])


def test_anchor_intermediate_changes(desks):
    """首尾文本相同也必须逐版计算，中间的删除与插入会改变原批注位置。"""
    mapped(desks,["abcd","ad","abcd"],2,1,bias="left",deleted=True)


def test_anchor_shift_at_each_step(desks):
    """连续编辑以每一步刚算出的坐标作为下一步的输入，steps 按版本升序保存。"""
    mapped(desks,["abc","Xabc","XabYc"],2,4,steps=[(0,0,1,3,False),(3,3,4,4,False)])


def test_anchor_bad_utf8_boundary(desks):
    """在北字的 UTF-8 字节中间或补充平面字符的 UTF-16 代理对中间放批注，均返回 422、error=range。"""
    a,_,_=desks
    editions(a,"北🌿")
    assert anchor(a,**{"from":1,"to":1,"at":2,"unit":"byte"}) == (422,{"error":"range"})
    assert anchor(a,**{"from":1,"to":1,"at":2,"unit":"utf16"}) == (422,{"error":"range"})


def test_proof_modes_reconstruct_both_historical_texts(desks):
    """第三版已发行，按词、行、句、字符的校样都能拼回所选第一版和第二版，表情完整。统一补丁只列这两版的增删行；不存在的版次返回 404。"""
    a,b,_=desks
    first,second="stage 🗞 draft.\nprint copy\n","stage 🚄 approved.\nnew copy\n"
    editions(a,first,second,"late copy\n",doc="proof")
    for mode in ("words","lines","sentences","characters"):
        status,row=b("GET",f"/editorial/proof/proof?from=1&to=2&mode={mode}")
        assert status==200 and row["mode"]==mode
        parts=row["parts"]
        assert "".join(r["text"] for r in parts if r["type"]!="added")==first
        assert "".join(r["text"] for r in parts if r["type"]!="removed")==second
        assert all(not any(0xD800 <= ord(ch) <= 0xDFFF for ch in r["text"]) for r in parts)
    status,patch=b("GET","/editorial/proof/proof?from=1&to=2&mode=patch")
    assert status==200 and "-print copy" in patch["patch"] and "+new copy" in patch["patch"]
    assert "late copy" not in patch["patch"]
    assert b("GET","/editorial/proof/proof?from=2&to=9&mode=patch")[0] == 404


def test_anchor_beyond_source(desks):
    """at 可以等于源版本末尾，但超过源范围必须返回 422；目标版本较长也不能借用目标长度。"""
    a,_,_=desks
    editions(a,"a","a dozen")
    assert anchor(a,**{"from":1,"to":2,"at":3}) == (422,{"error":"range"})


def test_anchor_reverse_editions(desks):
    """不接受从较新版倒推到较旧版。from 大于 to 或版本为零均返回 422 和 error=packet。"""
    a,_,_=desks
    editions(a,"a","b")
    assert [anchor(a,**{"from":x,"to":y,"at":0}) for x,y in ((2,1),(0,2))] == [(422,{"error":"packet"})]*2


def test_anchor_numeric_types(desks):
    """from、to 和 at 必须是 JSON 安全整数；数字字符串、布尔、负位置和超出安全范围的值返回 422。"""
    a,_,_=desks
    editions(a,"aa")
    for f,t,p in [("1",1,0),(1,True,0),(1,1,-1),(1,1,2**53)]:
        assert anchor(a,**{"from":f,"to":t,"at":p}) == (422,{"error":"packet"})


def test_anchor_unknown_unit_or_bias(desks):
    """unit 只允许 scalar、utf16、byte，bias 只允许 left、right。未知值返回 422 和 error=packet。"""
    a,_,_=desks
    editions(a,"abc")
    for extras in ({"unit":"bytes"},{"bias":"forward"},{"word":[]},):
        assert anchor(a,**{"from":1,"to":1,"at":0,**extras}) == (422,{"error":"packet"})


def test_anchor_missing_document(desks):
    """批注向不存在的文稿或尚未产生的目标版映射，均返回 404、error=revision，不能借用另一篇的同版号。"""
    a,_,_=desks
    editions(a,"A",doc="other")
    assert anchor(a,**{"from":1,"to":1,"at":0}) == (404,{"error":"revision"})
    assert anchor(a,doc="other",**{"from":1,"to":3,"at":0}) == (404,{"error":"revision"})


def test_missing_batch_row_can_be_filed_under_the_same_ticket_after_import(desks):
    """批单末项指定的历史版不存在，整单返回 404，原先有效的行也不能被领取。补录缺稿后另一工位用原票号重交，两行均可按首办顺序领取。"""
    a,b,_=desks
    assert post(a,"night edition",doc="first")[0] == 201
    ordered=[("first",1),("late",1)]
    assert repair_plan(a,"rescue",ordered,"scanner")[0] == 404
    assert repair_status(b,"rescue")[0] == 404
    assert post(b,"tape arrived",doc="late")[0] == 201
    status,registered=repair_plan(b,"rescue",ordered,"wire")
    assert status==201 and registered["coordinates"]=="characters"
    status,taken=take_repair(a,"rescue","day",count=2)
    assert status==200 and [row["doc"] for row in taken["rows"]] == ["first","late"]


def test_anchor_first_retired_version(desks):
    """范围跨过退稿后重发的版本，返回 409、error=retired 和遇到的第一份退稿版号。"""
    a,_,_=desks
    editions(a,"稿一")
    post(a,base=1,action="retire")
    post(a,"重发",base=2)
    assert anchor(a,**{"from":1,"to":3,"at":0}) == (409,{"error":"retired","rev":2})


def test_anchor_retired_source(desks):
    """只查询已退稿版本本身也返回 409 和该退稿的版本号。"""
    a,_,_=desks
    editions(a,"稿")
    post(a,base=1,action="retire")
    assert anchor(a,**{"from":2,"to":2,"at":0}) == (409,{"error":"retired","rev":2})


def test_anchor_frozen_revision_pair(desks):
    """指定历史范围只使用 from 至 to 的已存正文。后来的大改不会改变早先两版的映射。"""
    a,b,_=desks
    editions(a,"ab","aXYb","whole next desk")
    status,page=anchor(b,**{"from":1,"to":2,"at":1})
    assert (status,page.get("mapped"),[s["rev"] for s in page.get("steps",[])]) == (200,3,[2])


def test_anchor_historical_hit(desks):
    """旧目标版即使含相同单词，hit 也必须为 null；不得把当前版本的命中附在旧版批注上。"""
    a,b,_=desks
    editions(a,"Nord paper","Nord next")
    status,row=anchor(b,**{"from":1,"to":1,"at":1,"word":"nord"})
    assert (status,row.get("hit")) == (200,None)


def test_anchor_term_right_edge(desks):
    """命中区域采用 UTF-8 左闭右开区间。位置正好在词的 stop 时 hit 为 null。"""
    a,_,_=desks
    editions(a,"Nord news")
    status,row=anchor(a,**{"from":1,"to":1,"at":4,"word":"nord"})
    assert (status,row.get("hit")) == (200,None)


def test_anchor_term_occurrence(desks):
    """同一词有多处时要按映射位置选中那一处，hit 的 start、stop 和保留大小写的 match 与原生搜索一致。"""
    a,b,_=desks
    editions(a,"Tag xx TAG")
    status,row=anchor(b,**{"from":1,"to":1,"at":8,"word":"tag"})
    assert status == 200 and (row["hit"]["start"],row["hit"]["stop"],row["hit"]["match"]) == (7,10,"TAG")


def test_anchor_index_after_splice(desks):
    """跨端改稿后，用源版 scalar 位置映射到新词。搜索命中仍以目标版 UTF-8 字节偏移表达，和步记录的码点单位各自独立。"""
    a,b,_=desks
    editions(a,"界 North")
    post(b,"🧾",base=1,action="cut",begin=0,end=0)
    status,row=anchor(a,**{"from":1,"to":2,"at":3,"word":"NORTH"})
    assert status == 200 and (row["mapped"],row["hit"]["start"],row["hit"]["match"]) == (4,8,"North")


def test_anchor_anchor_reopen(desks):
    """网关重启后仍以持久版本重建映射，步内修订号和相邻版本的编辑区间均保留。"""
    a,_,restart=desks
    editions(a,"纸稿","纸新稿")
    with restart() as recovered:
        status,row=anchor(recovered,**{"from":1,"to":2,"at":1,"bias":"left"})
    assert status == 200 and row["steps"] == [{"rev":2,"start":1,"end":1,"after":2,"mapped":1,"deleted":False}]


def test_anchor_document_scope(desks):
    """两篇文档的版号相同，即使另文先被修订，批注只沿所选文档的历史移动。"""
    a,b,_=desks
    editions(a,"old","Xold",doc="one")
    editions(b,"old","olZd",doc="two")
    status,row=anchor(a,doc="two",**{"from":1,"to":2,"at":0})
    assert status == 200 and row["doc"] == "two" and row["mapped"] == 0 and row["steps"][0]["start"] == 2


def test_anchor_repair_is_not_an_edit(desks):
    """单独修复当前版索引不会产生文稿修订或额外映射步骤；同一历史范围得到相同的批注和正文命中。"""
    a,b,_=desks
    editions(a,"🧾 now","🧾 next")
    req={"from":1,"to":2,"at":3,"word":"next"}
    before=anchor(b,**req)
    assert recovery(a,"rebind",rev=2)[0] == 201 and finish(b,"rebind")[0] == 200
    after=anchor(a,**req)
    assert after == before and len(after[1]["steps"]) == 1 and after[1]["hit"]["match"] == "next"
