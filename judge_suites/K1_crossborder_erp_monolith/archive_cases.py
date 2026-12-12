import hashlib
import json
import sqlite3
from contextlib import closing
from docks import request, successful
from historical import install_archive, reply_tuples


def frame(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")


def closeout_batch_rejects_missing_slip(s):
    '关账批次的第二张退件不存在时返回 404，另一柜台看到库存、修订和回执都和关账前一样。'
    given = install_archive(s.env["SERVICE_DB"], "closeout_batch_rejects_missing_slip")
    base = given["base"]
    rows = given["rows"]
    tenant = given["tenant"]
    window = given["window"]
    wrong = [rows[0], {**rows[1], "return_ref":"absent"}]
    assert request(s, "closeout-commit", tenant, **{**window, "dispatches":wrong}) == (404, {"error":"unknown_return"})
    assert successful(s, "snapshot", tenant, station=1) == base
    assert request(s, "closeout-view", tenant, closeout="000009") == (404, {"error":"unknown_closeout"})


def closeout_cross_desk_commit(s):
    '新旧柜台同时关同一批，得到同一张修订 4 回执；按两件退货原来的仓位搬货，大额汇差仍精确到分。'
    given = install_archive(s.env["SERVICE_DB"], "closeout_cross_desk_commit")
    tenant = given["tenant"]
    window = given["window"]
    old = {"merchant":tenant,"folder":"000009","cutoff":3,
           "slips":[{"rma":"0001","dock":"N","fx":"1.00000001"},{"rma":"第二件","dock":"N","fx":"0.50"}]}
    result = s.simultaneous([("closeout-commit", {"tenant":tenant, **window}, "v3", 0),
                             ("closeout-commit", old, "v1", 1)])
    assert result[0] == result[1] and result[0][0] == 200, result
    receipt = result[0][1]
    assert receipt["closeout"] == "000009" and receipt["revision"] == 4, receipt
    assert [(row["ref"],row["moves"]) for row in receipt["dispatches"]] == [
        ("0001", [{"source":"W","destination":"N","units":2}]),
        ("第二件", [{"source":"E","destination":"N","units":2}]),
    ], receipt
    assert receipt["variance"] == "-9007199074597008", receipt


def closeout_archive_after_restart(s):
    '用旧版批号从重启的桌面柜台查询已完成的关账，拿到当初的明细和汇差。'
    given = install_archive(s.env["SERVICE_DB"], "closeout_archive_after_restart")
    receipt = given["receipt"]
    tenant = given["tenant"]
    s.restart(1)
    assert successful(s,"closeout-view",tenant,version="v2",batch_id="000009",station=1) == receipt


def closeout_changed_sequence(s):
    '已关账的批次把两张退件掉换顺序，返回 409 document_conflict，库存和修订保持已关账时的值。'
    given = install_archive(s.env["SERVICE_DB"], "closeout_changed_sequence")
    base = given["base"]
    rows = given["rows"]
    tenant = given["tenant"]
    window = given["window"]
    assert request(s,"closeout-commit",tenant,**{**window,"dispatches":rows[::-1]}) == (409,{"error":"document_conflict"})
    assert successful(s,"snapshot",tenant,station=1) == {**base,"revision":4,"stock":{"E":0,"W":4,"N":4}}


def closeout_settlements_enter_evidence(s):
    '关账后新建清关卷，两张结算单都进入该修订的证据清单，顺序和退件号可核对。'
    given = install_archive(s.env["SERVICE_DB"], "closeout_settlements_enter_evidence")
    tenant = given["tenant"]
    original = successful(s,"clearance-draft",tenant,packet="后档",revision=4)
    evidence = successful(s,"clearance-evidence",tenant,packet="后档")
    assert [row["record"]["ref"] for row in evidence["rows"] if row["bucket"] == "settlement"] == ["0001","第二件"]
    assert original["revision"] == evidence["revision"] == 4


def recovery_stale_book(s):
    '按关账前的修订申请冲回，返回 409 stale_book，已搬到目的仓的货不动。'
    given = install_archive(s.env["SERVICE_DB"], "recovery_stale_book")
    tenant = given["tenant"]
    stale = dict(closeout="000009", recovery="00088", revision=3, reason="交接🗂")
    assert request(s,"closeout-recovery-commit",tenant,**stale) == (409,{"error":"stale_book"})
    assert successful(s,"snapshot",tenant,station=0)["stock"] == {"E":0,"W":4,"N":4}


def recovery_reverse_original_movements(s):
    '两代柜台并发冲回同一批次，只出一张冲回单；逐分对消汇差，按原结算的逆序逐仓撤销搬运。'
    given = install_archive(s.env["SERVICE_DB"], "recovery_reverse_original_movements")
    stale = given["stale"]
    tenant = given["tenant"]
    correction = {**stale,"revision":4}
    old_correction = {"merchant":tenant,"folder":"000009","repair":"00088","cutoff":4,"note":"交接🗂"}
    retries = s.simultaneous([("closeout-recovery-commit",{**correction,"tenant":tenant},"v3",0),
                              ("closeout-recovery-commit",old_correction,"v1",1)])
    assert retries[0] == retries[1] and retries[0][0] == 200, retries
    replay = retries[0][1]
    assert replay["variance"] == "9007199074597008" and replay["revision"] == 5, replay
    assert replay["dispatches"] == [
        {"line":2,"ref":"第二件","variance":"9007199254740993"},
        {"line":1,"ref":"0001","variance":"-180143985"},
    ], replay
    assert replay["moves"] == [
        {"line":2,"warehouse":"N","units":-2},{"line":2,"warehouse":"E","units":2},
        {"line":1,"warehouse":"N","units":-2},{"line":1,"warehouse":"W","units":2},
    ], replay


def recovery_preserves_frozen_clearance(s):
    '重启后用旧版键取冲回单，库存回到关账前，原关账回执和之前冻结的清关证据仍逐项相同。'
    given = install_archive(s.env["SERVICE_DB"], "recovery_preserves_frozen_clearance")
    base = given["base"]
    evidence = given["evidence"]
    receipt = given["receipt"]
    replay = given["replay"]
    tenant = given["tenant"]
    s.restart(0)
    assert successful(s,"closeout-recovery-view",tenant,batch_id="000009",repair_id="00088",version="v2") == replay
    assert successful(s,"snapshot",tenant) == {**base,"revision":5}
    assert successful(s,"closeout-view",tenant,closeout="000009") == receipt
    assert successful(s,"clearance-evidence",tenant,packet="后档") == evidence


def recovery_already_applied(s):
    '已冲回的同一批次换一个冲回单号、带最新修订再提交，返回 409 closeout_already_recovered。'
    given = install_archive(s.env["SERVICE_DB"], "recovery_already_applied")
    correction = given["correction"]
    tenant = given["tenant"]
    second = {**correction,"recovery":"separate","revision":5}
    assert request(s,"closeout-recovery-commit",tenant,**second) == (409,{"error":"closeout_already_recovered"})


def evidence_wide_first_page(s):
    '读取两行一页的清关证据，首页首项是销售，超出 2^53 的原始金额逐分准确，且提供下一页游标。'
    given = install_archive(s.env["SERVICE_DB"], "evidence_wide_first_page")
    packet = given["packet"]
    tenant = given["tenant"]
    collection = []
    first = successful(s, "clearance-evidence", tenant, packet=packet, limit=2)
    current = first
    assert first["rows"][0]["bucket"] == "sale", first
    assert first["rows"][0]["record"]["total"] == "45035996273704975", first
    assert first["next"] is not None, first


def evidence_frozen_pages(s):
    '取首页后又出货并重启，旧版与桌面柜台能交替续页，行号从一连续到 count，不含后来销售，整卷签章按同一批行重算一致。'
    given = install_archive(s.env["SERVICE_DB"], "evidence_frozen_pages")
    collection = given["collection"]
    current = given["current"]
    first = given["first"]
    packet = given["packet"]
    tenant = given["tenant"]
    successful(s, "sale", tenant, order="late-海", units=1, unit_minor="5", rate="1", station=1)
    s.restart(1)
    aliases = [("v1", "envelope", "cursor", "max"), ("v2", "packet_id", "bookmark", "page_size")]
    step = 0
    while True:
        collection.extend(current["rows"])
        cursor = current["next"]
        if cursor is None:
            break
        edition, label, bookmark, page_size = aliases[step % 2]
        current = successful(s, "clearance-evidence", tenant, station=1, version=edition,
                             **{label:packet, bookmark:cursor, page_size:2})
        step += 1
        assert step < 20, current
    assert len(collection) == first["count"]
    assert [row["ordinal"] for row in collection] == list(range(1, len(collection) + 1))
    assert all(row["record"].get("doc") != "late-海" and row["record"].get("ref") != "late-海" for row in collection)
    frame = lambda value: json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode("ascii")
    expected = hashlib.sha256(frame([tenant,packet,2])+b"\n"+b"".join(
        frame([row["bucket"],row["record"]])+b"\n" for row in collection)).hexdigest()
    assert first["evidence_digest"] == current["evidence_digest"] == expected


def evidence_cursor_scope(s):
    '把一份清关卷的续页游标交给另一份新卷，返回 409 evidence_conflict。'
    given = install_archive(s.env["SERVICE_DB"], "evidence_cursor_scope")
    first = given["first"]
    tenant = given["tenant"]
    successful(s, "clearance-draft", tenant, packet="000011", revision=3)
    mismatch = request(s, "clearance-evidence", tenant, packet="000011", after=first["next"])
    assert mismatch == (409, {"error":"evidence_conflict"}), mismatch


def recount_needs_sealed_packet(s):
    '用已建档但尚未封卷的清关卷登记盘点，返回 409 unsealed_packet。'
    given = install_archive(s.env["SERVICE_DB"], "recount_needs_sealed_packet")
    tenant = given["tenant"]
    order = dict(recount="00现场",lines=[])
    assert request(s, "recount-stage", tenant, packet="missing", revision=3, **order) == (404, {"error":"unknown_packet"})
    assert request(s, "recount-stage", tenant, packet="000011", revision=2, **order) == (409, {"error":"recount_conflict"})
    assert request(s,"recount-stage",tenant,packet="000011",recount="00现场",revision=3,lines=[]) == (409,{"error":"unsealed_packet"})
    assert request(s,"recount-view",tenant,packet="000011",recount="00现场") == (404,{"error":"unknown_recount"})


def recount_union_and_wide_totals(s):
    '对封卷上报一个仓、漏报一个仓、另报一个新仓，逐仓分别判为 count、missing、unexpected，并精确合计超过 64 位的实盘数量。'
    given = install_archive(s.env["SERVICE_DB"], "recount_union_and_wide_totals")
    tenant = given["tenant"]
    submitted = [{"warehouse":"E","units":"4"}, {"warehouse":"extern-外","units":"9223372036854775807"}]
    stage = successful(s,"recount-stage",tenant,packet="000011",recount="00005",revision=3,lines=submitted)
    assert stage["total_expected"] == "10" and stage["total_observed"] == "9223372036854775811", stage
    assert stage["state"] == "review", stage
    assert [(r["warehouse"],r["difference"],r["kind"]) for r in stage["rows"]] == [
        ("E","1","count"),("W","-7","missing"),("extern-外","9223372036854775807","unexpected"),
    ], stage


def recount_legacy_replay(s):
    '旧柜台换仓行顺序并用 004 重交同一次盘点，返回原回执；补入原先没报的零库存仓则返回 409 recount_conflict。'
    given = install_archive(s.env["SERVICE_DB"], "recount_legacy_replay")
    stage = given["stage"]
    submitted = given["submitted"]
    tenant = given["tenant"]
    old = {"merchant":tenant,"envelope":"000011","paper":"00005","cutoff":3,
           "shelves":[{"depot":"extern-外","quantity":"9223372036854775807"},{"depot":"E","quantity":"004"}]}
    assert s.send("recount-stage",old,"v1",1) == (200,stage)
    changed = [*submitted,{"warehouse":"W","units":"0"}]
    assert request(s,"recount-stage",tenant,packet="000011",recount="00005",revision=3,lines=changed) == (409,{"error":"recount_conflict"})


def recount_frozen_signature(s):
    '查询已登记的盘点，按卷号、盘点号、修订及逐仓的应有数、实盘数、差数和类型重算，签章一致。'
    given = install_archive(s.env["SERVICE_DB"], "recount_frozen_signature")
    tenant = given["tenant"]
    stage = successful(s,"recount-view",tenant,packet="000011",recount="00005")
    frame = lambda value: json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",", ":")).encode("ascii")
    marks = [[r[key] for key in ("warehouse","expected","observed","difference","kind")] for r in stage["rows"]]
    assert stage["digest"] == hashlib.sha256(frame([tenant,["000011","00005"],3])+b"\n"+b"".join(frame(row)+b"\n" for row in marks)).hexdigest()


def recount_rejects_wrong_digest(s):
    '用另一个摘要批准待复核的盘差，返回 409 recount_conflict，原盘点仍待复核。'
    given = install_archive(s.env["SERVICE_DB"], "recount_rejects_wrong_digest")
    tenant = given["tenant"]
    invalid = request(s,"recount-approve",tenant,packet="000011",recount="00005",revision=3,digest="e"*64)
    assert invalid == (409,{"error":"recount_conflict"}), invalid

    assert successful(s,"recount-view",tenant,packet="000011",recount="00005")["state"] == "review"


def recount_concurrent_approval(s):
    '两个桌面柜台同时批准同一张有盘差的回执，均得到同一份 differences，实际库存不因盘差自动调整。'
    given = install_archive(s.env["SERVICE_DB"], "recount_concurrent_approval")
    stage = given["stage"]
    tenant = given["tenant"]
    terminal = {"account":tenant,"packet_id":"000011","count_no":"00005","book_revision":3,"checksum":stage["digest"]}
    outcomes = s.simultaneous([("recount-approve",terminal,"v2",index%2) for index in range(5)])
    assert outcomes == [(200,{**stage,"state":"differences"})]*5, outcomes
    assert successful(s,"snapshot",tenant)["stock"] == {"E":3,"W":7}


def recount_audit_stations(s):
    '从另一柜台查已批准的盘点，审计依次列原登记及批准各一次，保留各自柜台来源和修订。'
    given = install_archive(s.env["SERVICE_DB"], "recount_audit_stations")
    tenant = given["tenant"]
    audit = successful(s,"recount-audit",tenant,packet="000011",recount="00005",station=1)
    assert audit["events"] == [{"stage":"stage","station":"office","revision":3},
                              {"stage":"approve","station":"desktop","revision":3}], audit


def recount_superseded_by_sale(s):
    '登记盘点到批准之间又出货，新盘点变为 superseded，同卷此前已经批准的盘差保持 differences。'
    given = install_archive(s.env["SERVICE_DB"], "recount_superseded_by_sale")
    tenant = given["tenant"]
    stale_count = successful(s,"recount-stage",tenant,packet="000011",recount="00006",revision=3,lines=[])
    successful(s,"sale",tenant,order="one-more",units=1,unit_minor="1",rate="1")
    assert successful(s,"recount-approve",tenant,packet="000011",recount="00006",revision=3,digest=stale_count["digest"])["state"] == "superseded"
    assert successful(s,"recount-view",tenant,packet="000011",recount="00005")["state"] == "differences"


def handoff_excludes_superseded(s):
    '已被新出货取代的盘点不能用来冻结交班，返回 409 handoff_not_ready。'
    given = install_archive(s.env["SERVICE_DB"], "handoff_excludes_superseded")
    tenant = given["tenant"]
    assert request(s,"handoff-freeze",tenant,handoff="000001",packet="000011",recount="00006",revision=3) == (409,{"error":"handoff_not_ready"})


def handoff_rejects_corrupt_evidence(s):
    '分别遇到历史盘点差数与签章被写坏的账本，冻结交班两次均返回 409 inconsistent_handoff，不能留下可查询的半份交班。'
    given = install_archive(s.env["SERVICE_DB"], "handoff_rejects_corrupt_evidence")
    stage = given["stage"]
    tenant = given["tenant"]
    handoff = {"handoff":"000001","packet":"000011","recount":"00005","revision":3}
    with closing(sqlite3.connect(s.env["SERVICE_DB"],timeout=2)) as db:
        statement = "UPDATE recount_row SET difference=? WHERE tenant=? AND packet=? AND recount=? AND warehouse=?"
        with db:
            db.execute(statement,("2",tenant,"000011","00005","E"))
        assert request(s,"handoff-freeze",tenant,**handoff) == (409,{"error":"inconsistent_handoff"})
        assert request(s,"handoff-view",tenant,handoff="000001") == (404,{"error":"unknown_handoff"})
        with db:
            db.execute(statement,("1",tenant,"000011","00005","E"))
            db.execute("UPDATE recount_batch SET digest=? WHERE tenant=? AND packet=? AND recount=?",
                       ("d"*64,tenant,"000011","00005"))
        assert request(s,"handoff-freeze",tenant,**handoff) == (409,{"error":"inconsistent_handoff"})
        with db:
            db.execute("UPDATE recount_batch SET digest=? WHERE tenant=? AND packet=? AND recount=?",
                       (stage["digest"],tenant,"000011","00005"))


def handoff_frozen_digest(s):
    '冻结已批准盘差的交班，使用封卷时的库存及四类证据条数，按文档顺序重算的摘要与回执一致。'
    given = install_archive(s.env["SERVICE_DB"], "handoff_frozen_digest")
    handoff = given["handoff"]
    tenant = given["tenant"]
    document = successful(s,"handoff-freeze",tenant,**handoff)
    material = document["document"]
    assert document["revision"] == 3 and document["acknowledgement"] is None, document
    assert material["packet"]["stock"] == {"E":3,"W":7}, document
    assert material["counts"] == {"sale":2,"return":1,"settlement":0,"move":5}, document
    assert sum(material["counts"].values()) == len(material["rows"]), document
    frames = [[tenant,["000011","00005","000001"],3],material["packet"],material["recount"],
              material["evidence_digest"],material["counts"],*material["rows"]]
    checksum = hashlib.sha256(b"".join(frame(row)+b"\n" for row in frames)).hexdigest()
    assert document["digest"] == checksum, document


def handoff_ack_checks_digest(s):
    '交班号和修订正确但确认摘要错误，返回 409 handoff_conflict，并保留未确认的状态。'
    given = install_archive(s.env["SERVICE_DB"], "handoff_ack_checks_digest")
    tenant = given["tenant"]
    assert request(s,"handoff-ack",tenant,handoff="000001",revision=3,digest="5"*64) == (409,{"error":"handoff_conflict"})

    assert successful(s,"handoff-view",tenant,handoff="000001")["acknowledgement"] is None


def handoff_parallel_ack(s):
    '旧柜台并发六次确认同一交班，只留下相同的确认，保留原始备注、签章和柜台来源。'
    given = install_archive(s.env["SERVICE_DB"], "handoff_parallel_ack")
    checksum = given["checksum"]
    tenant = given["tenant"]
    acknowledgement = {"merchant":tenant,"folio":"000001","cutoff":3,"seal":checksum,"memo":"货单 🧾"}
    results = s.simultaneous([("handoff-ack",acknowledgement,"v1",idx%2) for idx in range(6)])
    assert all(status==200 and item==results[0][1] for status,item in results),results
    assert results[0][1]["acknowledgement"] == {"revision":3,"digest":checksum,"note":"货单 🧾","station":"counter"}


def handoff_ack_persists(s):
    '柜台重启后另一版按文件号取回同一确认，更改备注再确认返回冲突，期间独立发生的销售库存仍然有效。'
    given = install_archive(s.env["SERVICE_DB"], "handoff_ack_persists")
    checksum = given["checksum"]
    results = reply_tuples(given["results"])
    tenant = given["tenant"]
    s.restart(1)
    assert successful(s,"handoff-view",tenant,file_id="000001",station=1,version="v2") == results[0][1]
    assert request(s,"handoff-ack",tenant,handoff="000001",revision=3,digest=checksum,note="changed") == (409,{"error":"handoff_conflict"})
    assert successful(s,"snapshot",tenant)["stock"] == {"E":2,"W":7}


CASES = (
    closeout_batch_rejects_missing_slip,
    closeout_cross_desk_commit,
    closeout_archive_after_restart,
    closeout_changed_sequence,
    closeout_settlements_enter_evidence,
    recovery_stale_book,
    recovery_reverse_original_movements,
    recovery_preserves_frozen_clearance,
    recovery_already_applied,
    evidence_wide_first_page,
    evidence_frozen_pages,
    evidence_cursor_scope,
    recount_needs_sealed_packet,
    recount_union_and_wide_totals,
    recount_legacy_replay,
    recount_frozen_signature,
    recount_rejects_wrong_digest,
    recount_concurrent_approval,
    recount_audit_stations,
    recount_superseded_by_sale,
    handoff_excludes_superseded,
    handoff_rejects_corrupt_evidence,
    handoff_frozen_digest,
    handoff_ack_checks_digest,
    handoff_parallel_ack,
    handoff_ack_persists,
)
