"""Origin-desk acceptance checks. Historical imports provide independent starting points."""
from contextlib import closing
import json
import random
import sqlite3
from uuid import uuid4

from origin_oracle import possibilities


def want(actual, expected, detail):
    assert actual == expected, f"{detail}: expected {expected!r}, got {actual!r}"


def wire(service, tenant, action, version="v3", station=0, **fields):
    tenant_key = {"v1": "merchant", "v2": "account", "v3": "tenant"}[version]
    return service.send(action, {tenant_key: tenant, **fields}, version, station)


def success(service, tenant, action, **fields):
    status, reply = wire(service, tenant, action, **fields)
    assert status == 200, f"{action} {fields!r}: expected HTTP 200, got {status}, {reply!r}"
    return reply


def error(service, tenant, action, code, status=409, **fields):
    want(wire(service, tenant, action, **fields), (status, {"error": code}), f"{action} {fields!r}")


def merchant(service):
    tenant = "原产地-" + uuid4().hex
    success(service, tenant, "open", stock={"E": 3})
    return tenant


def row(lot, units, marked=None):
    result = {"lot": list(lot), "units": units}
    if marked is not None:
        result["marked"] = list(marked)
    return result


def receipt(at, lot, units, marked=None):
    return {"at": at, "kind": "receipt", "output": row(lot, units, marked)}


def mix(at, ins, outs, loss=0, loss_marks=None):
    event = {"at": at, "kind": "mix", "inputs": ins, "outputs": outs}
    if loss or loss_marks is not None:
        event["loss"] = {"units": loss}
        if loss_marks is not None:
            event["loss"]["marked"] = list(loss_marks)
    return event


def stored(event):
    if event is None:
        return None
    def leg(line):
        return {**line, "marked": line.get("marked", [0, line["units"]])}
    if event["kind"] == "receipt":
        return {**event, "output": leg(event["output"])}
    data = {**event, "loss": leg(event.get("loss", {"units": 0}))}
    for side in ("inputs", "outputs"):
        data[side] = sorted(map(leg, event[side]), key=lambda r: r["lot"])
    return data


def load_ledger(service, tenant, book, notices):
    """Import accepted original notices in their recorded order, never service responses."""
    with closing(sqlite3.connect(service.env["SERVICE_DB"], timeout=3)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute("SELECT notice,root,known FROM origin_notices WHERE tenant=? AND book=? ORDER BY known",
                          (tenant, book)).fetchall()
        roots = {name: root for name, root, _ in rows}
        heads = {root: name for name, root, _ in rows}
        known = rows[-1][2] if rows else 0
        for name, prior, event in notices:
            root = name if prior is None else roots[prior]
            assert name not in roots and (prior is None or heads[root] == prior)
            roots[name] = root
            heads[root] = name
            known += 1
            payload = json.dumps(stored(event), ensure_ascii=True, sort_keys=True, separators=(",", ":"))
            db.execute("INSERT INTO origin_notices(tenant,book,known,notice,root,replaces,event) "
                       "VALUES (?,?,?,?,?,?,?)", (tenant, book, known, name, root, prior, payload))
    return known


def start(service, events, *, book="海运-0001"):
    tenant = merchant(service)
    notices = [(f"作业-{i:02}", None, event) for i, event in enumerate(events, 1)]
    known = load_ledger(service, tenant, book, notices)
    return tenant, book, known


def query(book, lots, through=100, allow=0):
    return {"book": book, "through": through, "lots": [list(lot) for lot in lots], "allow": allow}


def result(q, known, counts):
    units, low, high = counts
    decision = "issue" if high <= q["allow"] else "deny" if low > q["allow"] else "hold"
    return {**q, "lots": sorted(q["lots"]), "known": known, "units": units, "minimum": low,
            "maximum": high, "decision": decision}


def check_range(s, t, q, known, counts, *, explicit=False, version="v3", station=0):
    fields = {**q, "known": known} if explicit else q
    expected = result(q, known, counts)
    want(wire(s, t, "origin-range", version=version, station=station, **fields),
         (200, expected), f"origin-range {fields!r}")
    return expected


def draft(s, t, folder):
    return success(s, t, "clearance-draft", packet=folder, revision=0)


def seal(s, t, folder):
    return success(s, t, "clearance-seal", packet=folder["packet"], revision=folder["revision"],
                   digest=folder["digest"])


def archived_certificate(s, tenant, packet, sheet, request, document):
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO origin_certificates(tenant,packet,sheet,request,document) VALUES (?,?,?,?,?)",
                   (tenant, packet, sheet, json.dumps(request), json.dumps(document)))


RAW = ("到货", "007")
OTHER = ("到货", "7")
X = ("出口", "X")
Y = ("出口", "Y")
Z = ("出口", "Z")
S = ("转运", "S")
U = ("转运", "U")
V = ("转运", "V")


def origin_whole_piece_bounds_control_certificate_thresholds(s):
    """五件出口货可能含二至四件涉源货，三个门槛分别判为超限、待核、可出证。"""
    events = [receipt(1, RAW, 4, (4, 4)), receipt(2, OTHER, 3, (0, 0)),
              mix(3, [row(RAW, 4), row(OTHER, 3)], [row(X, 5), row(Y, 2)])]
    t, book, known = start(s, events)
    for cap in (1, 2, 3, 4):
        check_range(s, t, query(book, [X], allow=cap), known, (5, 2, 4))


def origin_joint_boxes_cannot_both_claim_the_same_pieces(s):
    """两箱各自最多三件涉源，一起报时只能有二至四件；整批八件正好含四件涉源。"""
    events = [receipt(1, RAW, 4, (4, 4)), receipt(2, OTHER, 4, (0, 0)),
              mix(3, [row(RAW, 4), row(OTHER, 4)], [row(X, 3), row(Y, 3), row(Z, 2)])]
    t, book, known = start(s, events)
    for lots, counts in (([Y, X], (6, 2, 4)), ([X], (3, 0, 3)), ([Y], (3, 0, 3)),
                         ([Z, X, Y], (8, 4, 4))):
        check_range(s, t, query(book, lots, allow=3), known, counts)


def nested_events(scale=1):
    def piece(lot, n, marked=None):
        return row(lot, n * scale, None if marked is None else [v * scale for v in marked])
    return [
        receipt(1, RAW, 4 * scale, (4 * scale, 4 * scale)),
        receipt(2, OTHER, 4 * scale, (0, 0)),
        mix(3, [piece(RAW, 4), piece(OTHER, 4)], [piece(X, 4), piece(Y, 4)]),
        mix(4, [piece(X, 3), piece(Y, 1)], [piece(S, 2), piece(U, 1)], scale, (0, 0)),
        mix(5, [piece(S, 2), piece(Y, 2, (1, 2))], [piece(X, 2, (0, 1)), piece(Z, 2)]),
    ]


def origin_repacked_lots_keep_shared_ancestry_and_leftovers(s):
    """同批被分拆、合箱又回到原箱号。核对每箱余量及六组联合申报，不能把同一批来源算两遍。"""
    events = nested_events()
    t, book, known = start(s, events)
    for lots in ((X, Z), (Y, U, Z), (X, U), (X, Y, Z, U), (Y, S), (X, Y)):
        expected = possibilities(events, lots)
        assert expected is not None
        check_range(s, t, query(book, lots, allow=2), known, expected)


def origin_bounded_draw_and_recorded_waste_constrain_the_manifest(s):
    """收货单只给区间，抽包和报废单另有点数。剩货、出箱和全部报废均须符合这三张单。"""
    events = [
        receipt(1, RAW, 5, (3, 4)), receipt(2, OTHER, 3, (0, 1)),
        mix(3, [row(RAW, 4, (2, 3)), row(OTHER, 2, (0, 1))],
            [row(X, 3, (1, 2)), row(Y, 1)], 2, (1, 1)),
        mix(4, [row(X, 1, (1, 1))], [], 1, (1, 1)),
    ]
    t, book, known = start(s, events)
    for through, lots in ((3, (X, Y)), (3, (RAW, Y)), (4, (X, Y)),
                          (4, (RAW, OTHER, X, Y)), (4, (X, RAW))):
        expected = possibilities(events[:through], lots)
        assert expected is not None
        check_range(s, t, query(book, lots, through, 1), known, expected)


def origin_later_tally_changes_the_bound_of_an_untouched_sibling(s):
    """另一个出口箱后来逐包点出了三件涉源；原本零到四件的未开箱同批货现可确证一件。"""
    events = [
        receipt(1, RAW, 4, (4, 4)), receipt(2, OTHER, 4, (0, 0)),
        mix(3, [row(RAW, 4), row(OTHER, 4)], [row(X, 4), row(Y, 4)]),
        mix(4, [row(Y, 4)], [row(U, 2, (2, 2)), row(V, 2, (1, 1))]),
    ]
    t, book, known = start(s, events)
    check_range(s, t, query(book, [X], 4, 1), known, (4, 1, 1))
    check_range(s, t, query(book, [X], 3, 1), known, (4, 0, 4), explicit=True, station=1)
    check_range(s, t, query(book, [V, X], 4, 1), known, (6, 2, 2))
    check_range(s, t, query(book, [Y], 4, 0), known, (0, 0, 0))


def origin_stock_and_origin_must_exist_before_withdrawal(s):
    """未来收货不能补平早先出库，后来补登的早班收货可以。箱号相同的自转入库也须先有实货。"""
    t = merchant(s)
    book = "补录-1"
    one = receipt(10, RAW, 1, (0, 0))
    later = receipt(30, RAW, 2, (2, 2))
    unload = mix(20, [row(RAW, 2, (1, 1))], [row(X, 2)])
    load_ledger(s, t, book, [("早收", None, one), ("晚收", None, later), ("出箱", None, unload)])
    error(s, t, "origin-range", "origin_evidence_conflict", **query(book, [X], 40, 2))
    error(s, t, "origin-range", "origin_evidence_conflict", **query(book, [Z], 20, 2))
    load_ledger(s, t, book, [("补登", None, receipt(15, RAW, 1, (1, 1)))])
    check_range(s, t, query(book, [X], 20, 1), 4, (2, 1, 1))
    check_range(s, t, query(book, [RAW], 40, 2), 4, (2, 2, 2))
    other = "箱号不变"
    load_ledger(s, t, other, [("换箱", None, mix(4, [row(RAW, 2)], [row(RAW, 2)]))])
    error(s, t, "origin-range", "origin_evidence_conflict", **query(other, [RAW]))


def origin_contradictory_mark_tallies_have_no_legal_allocation(s):
    """总件数足够，先抽走的涉源件却超过当时仓内数量；撤掉错误点数后可恢复原时间的申报。"""
    events = [receipt(1, RAW, 3, (0, 0)),
              mix(2, [row(RAW, 2, (1, 2))], [row(X, 2)]),
              receipt(3, RAW, 5, (5, 5))]
    t, book, known = start(s, events)
    error(s, t, "origin-range", "origin_evidence_conflict", **query(book, [X]))
    revised = mix(2, [row(RAW, 2, (0, 0))], [row(X, 2)])
    load_ledger(s, t, book, [("重数", "作业-02", revised)])
    check_range(s, t, query(book, [RAW, X], 2, 0), known + 1, (3, 0, 0))
    error(s, t, "origin-range", "origin_evidence_conflict", **query(book, [X]), known=known)


def origin_site_owns_the_external_lot_and_empty_lots_stay_identifiable(s):
    """两个库共用外部批号，前导零另有一批。已提空的老批号可报零，陌生批号不可报。"""
    dock_a, dock_b, short = ("北库", "00017"), ("南库", "00017"), ("北库", "17")
    events = [receipt(3, dock_b, 3, (3, 3)), receipt(4, short, 3, (1, 1)),
              receipt(5, dock_a, 4, (0, 0)), mix(6, [row(dock_b, 3)], [row(X, 3)])]
    t, book, known = start(s, events)
    check_range(s, t, query(book, [dock_a, dock_b, short]), known, (7, 1, 1), version="v1")
    check_range(s, t, query(book, [dock_b]), known, (0, 0, 0))
    error(s, t, "origin-range", "unknown_origin_lot", 404, **query(book, [("南库", "17")]))
    error(s, t, "origin-range", "invalid_origin", 422, **query(book, [dock_a, dock_a]))


def origin_corrections_replace_before_applying_the_work_cutoff(s):
    """更正可把作业移到查询时点之后。撤销后恢复须接在撤销回执上，早先的收文视图仍能重读。"""
    t = merchant(s)
    book = "转时-1"
    data = [("批单", None, receipt(2, RAW, 4, (0, 0))),
            ("更正", "批单", receipt(8, RAW, 4, (2, 2))),
            ("作废", "更正", None),
            ("重新核实", "作废", receipt(4, RAW, 4, (4, 4)))]
    load_ledger(s, t, book, data)
    check_range(s, t, query(book, [RAW], 5, 0), 1, (4, 0, 0), explicit=True, version="v1")
    error(s, t, "origin-range", "unknown_origin_lot", 404, **query(book, [RAW], 5), known=2)
    check_range(s, t, query(book, [RAW], 8, 1), 2, (4, 2, 2), explicit=True)
    error(s, t, "origin-range", "unknown_origin_lot", 404, **query(book, [RAW]), known=3)
    check_range(s, t, query(book, [RAW], 5, 0), 4, (4, 4, 4))
    error(s, t, "origin-range", "origin_ahead", **query(book, [RAW]), known=5)


def origin_equal_work_numbers_keep_the_first_slip_order(s):
    """同一作业流水上的提货单先寄到，收货单后到；实际顺序看原票号，更正换名也不能改顺序。"""
    t = merchant(s)
    book = "同一班次"
    load_ledger(s, t, book, [
        ("B出", None, mix(4, [row(RAW, 1)], [row(X, 1)])),
        ("A收", None, receipt(4, RAW, 2, (2, 2))),
        ("Z补", "A收", receipt(4, RAW, 2, (0, 0))),
    ])
    check_range(s, t, query(book, [X], 4, 0), 3, (1, 0, 0))
    check_range(s, t, query(book, [X], 4, 0), 2, (1, 1, 1), explicit=True, station=1)


def origin_amended_slip_replays_its_first_acknowledgement(s):
    """已更正的旧混装单换柜台重送，行序与省略的默认值不改原回执。同号改内容和无效单各有回包。"""
    old = mix(2, [row(RAW, 1), row(OTHER, 2)], [row(X, 2), row(Y, 1)])
    new = mix(2, [row(RAW, 1), row(OTHER, 2)], [row(X, 1), row(Y, 2)])
    t = merchant(s)
    book = "重放"
    load_ledger(s, t, book, [("收1", None, receipt(1, RAW, 1, (1, 1))),
                             ("收2", None, receipt(1, OTHER, 2, (0, 0))),
                             ("0007", None, old), ("补单", "0007", new)])
    resent = stored(old)
    resent["inputs"].reverse()
    resent["outputs"].reverse()
    ack = {"book": book, "notice": "0007", "root": "0007", "known": 3, "replaces": None}
    want(wire(s, t, "origin-record", book=book, notice="0007", event=resent, version="v1", station=1),
         (200, ack), "旧混装单重放")
    error(s, t, "origin-record", "origin_notice_conflict", book=book, notice="0007", event=new)
    broken = {**old, "loss": {"units": 1}}
    error(s, t, "origin-record", "invalid_origin", 422, book=book, notice="0007", event=broken)
    error(s, t, "origin-record", "unknown_origin_notice", 404, book=book, notice="新", replaces="不存在", event=None)
    other = "同号另一册"
    success(s, t, "origin-record", book=other, notice="0007", event=receipt(1, RAW, 1, (1, 1)))
    check_range(s, t, query(other, [RAW]), 1, (1, 1, 1))


def origin_two_desks_correct_one_predecessor_once(s):
    """两柜同时更正同一前件只能收一个，另一柜沿新前件补录后收文序号连续，第一份仍可重印。"""
    t, book, _ = start(s, [receipt(1, RAW, 3, (0, 0))])
    original = "作业-01"
    successors = [("桌面", receipt(1, RAW, 3, (1, 1))), ("口岸", receipt(1, RAW, 3, (3, 3)))]
    outcomes = s.simultaneous([("origin-record", {"tenant": t, "book": book, "notice": n,
                                                   "replaces": original, "event": e}, "v3", i)
                               for i, (n, e) in enumerate(successors)])
    want(sorted(status for status, _ in outcomes), [200, 409], f"同前件并发 {outcomes!r}")
    winner = next(i for i, (status, _) in enumerate(outcomes) if status == 200)
    win_name, win_event = successors[winner]
    loser_name, loser_event = successors[1-winner]
    want(outcomes[1-winner], (409, {"error": "origin_replaced"}), "被抢先的更正")
    win_ack = {"book": book, "notice": win_name, "replaces": original, "root": original, "known": 2}
    want(outcomes[winner], (200, win_ack), "接收更正回执")
    next_ack = {**win_ack, "notice": loser_name, "replaces": win_name, "known": 3}
    want(wire(s, t, "origin-record", book=book, notice=loser_name, replaces=win_name, event=loser_event),
         (200, next_ack), "修正前件后重报")
    s.restart(1)
    want(wire(s, t, "origin-record", book=book, notice=win_name, replaces=original, event=win_event,
              version="v2", station=1), (200, win_ack), "前一柜原回执")
    m = loser_event["output"]["marked"][0]
    check_range(s, t, query(book, [RAW]), 3, (3, m, m))



def origin_appendix_uses_the_seal_clock_between_draft_and_print(s):
    """制卷、封卷、打印三次看到的来源不同。晚开证页沿用封卷那次收文，营业修订仍为原值。"""
    t, book, _ = start(s, [receipt(1, RAW, 4, (0, 0))])
    folder = draft(s, t, "口岸-007")
    load_ledger(s, t, book, [("核验", "作业-01", receipt(1, RAW, 4, (1, 1)))])
    seal(s, t, folder)
    load_ledger(s, t, book, [("晚函", "核验", receipt(1, RAW, 4, (4, 4)))])
    q = query(book, [RAW], 10, 1)
    check_range(s, t, q, 3, (4, 4, 4))
    expected = {"packet": "口岸-007", "sheet": "证-0", "revision": 0, **result(q, 2, (4, 1, 1))}
    want(wire(s, t, "origin-file", packet="口岸-007", sheet="证-0", **q, station=1),
         (200, expected), "按原清关封卷时点首次补打证页")
    # Sending the existing clearance seal twice must not move its origin-evidence cutoff.
    seal(s, t, folder)
    q2 = {**q, "allow": 2}
    expected2 = {"packet": "口岸-007", "sheet": "证-1", "revision": 0, **result(q2, 2, (4, 1, 1))}
    want(wire(s, t, "origin-file", packet="口岸-007", sheet="证-1", **q2),
         (200, expected2), "已封卷的原件重放")
    folder2 = draft(s, t, "后一卷")
    seal(s, t, folder2)
    error(s, t, "origin-file", "origin_over_limit", packet="后一卷", sheet="证-0", **q)
    want(success(s, t, "snapshot", station=1)["revision"], 0, "原产地柜不推进营业账")


def origin_old_certificate_survives_new_paper_and_counter_restart(s):
    """仓内有更正后，另一柜台重印历史证页并重送换序申报，均保留原实物范围和首印时点。"""
    t, book, _ = start(s, [receipt(1, RAW, 2, (1, 1)), receipt(3, X, 3, (1, 1))])
    folder, sheet = "000证卷", "01"
    seal(s, t, draft(s, t, folder))
    q = query(book, [RAW, X], 5, 2)
    q["lots"].sort()
    expected = {"packet": folder, "sheet": sheet, "revision": 0, **result(q, 2, (5, 2, 2))}
    # Import the issued old sheet itself. A broken modern filing path must not block a reprint test.
    archived_certificate(s, t, folder, sheet, q, expected)
    load_ledger(s, t, book, [("拆封核实", "作业-01", receipt(1, RAW, 2, (2, 2)))])
    s.restart(0)
    want(wire(s, t, "origin-copy", packet=folder, sheet=sheet, version="v1"), (200, expected), "重印历史证页")
    resent = {**q, "lots": list(reversed(q["lots"]))}
    want(wire(s, t, "origin-file", packet=folder, sheet=sheet, **resent, version="v2", station=1),
         (200, expected), "同页换序重放")
    error(s, t, "origin-file", "origin_sheet_conflict", packet=folder, sheet=sheet, **{**q, "allow": 1})
    error(s, t, "origin-file", "invalid_origin", 422, packet=folder, sheet=sheet, **{**q, "lots": []})
    check_range(s, t, q, 3, (5, 3, 3))


def origin_only_proven_goods_can_occupy_a_certificate_number(s):
    """封卷保留区间。证据不足与确定超限分开退件，两次退件均不占页号，恰好达标后可签出。"""
    t, book, _ = start(s, [receipt(1, X, 5, (2, 4))])
    name, sheet = "封查", "08"
    folder = draft(s, t, name)
    q = query(book, [X], 2, 2)
    error(s, t, "origin-file", "unknown_packet", 404, packet="不存在", sheet=sheet, **q)
    error(s, t, "origin-file", "unsealed_packet", packet=name, sheet=sheet, **q)
    seal(s, t, folder)
    error(s, t, "origin-file", "origin_not_proven", packet=name, sheet=sheet, **q)
    error(s, t, "origin-file", "origin_over_limit", packet=name, sheet=sheet, **{**q, "allow": 1})
    error(s, t, "origin-copy", "unknown_origin_sheet", 404, packet=name, sheet=sheet)
    q = {**q, "allow": 4}
    expected = {"packet": name, "sheet": sheet, "revision": 0, **result(q, 1, (5, 2, 4))}
    want(wire(s, t, "origin-file", packet=name, sheet=sheet, **q), (200, expected), "上界恰好达标")
    error(s, t, "origin-file", "invalid_origin", 422, packet=name, sheet=sheet, **q, known=1)


def origin_empty_cutoff_cannot_import_another_trace_or_tenant(s):
    """先封空册后补同名记录，或另一商户已经收到了同册同号货，两者都不能补进这份封卷。"""
    t, book, _ = start(s, [receipt(1, X, 2, (0, 0))])
    late_book, name = "晚开册", "1号卷"
    seal(s, t, draft(s, t, name))
    t2 = merchant(s)
    load_ledger(s, t2, late_book, [("同票", None, receipt(1, X, 3, (1, 1)))])
    seal(s, t2, draft(s, t2, name))
    load_ledger(s, t, late_book, [("同票", None, receipt(1, X, 3, (3, 3)))])
    q = query(late_book, [X], 9, 3)
    error(s, t, "origin-file", "unknown_origin_lot", 404, packet=name, sheet="01", **q)
    check_range(s, t, q, 1, (3, 3, 3))
    expected = {"packet": name, "sheet": "01", "revision": 0, **result(q, 1, (3, 1, 1))}
    want(wire(s, t2, "origin-file", packet=name, sheet="01", **q), (200, expected), "另一商户同卷同册")
    check_range(s, t, query(book, [X]), 1, (2, 0, 0))


def origin_bulk_repacking_scales_by_pieces_without_rounding(s):
    """整批按 100003 件装一个提货单位，三仓合报精确到件，沿用旧比例会给出不同结论。"""
    scale = 100003
    events = nested_events(scale)
    t, book, known = start(s, events)
    # A four-piece intake is the only marked source. The small twin of this manifest
    # enumerates every integer witness. These bounds are also checked by hand in the audit.
    for lots, small_bounds in (((X, Z), (5, 2, 4)), ((X, Y), (4, 1, 3)),
                               ((Y, U, Z), (4, 2, 4)), ((X, U, Y, Z), (7, 4, 4))):
        expected = tuple(value * scale for value in small_bounds)
        check_range(s, t, query(book, lots, 5, 2 * scale), known, expected)


def sampled_manifest(seed):
    """Generate papers around one witnessed allocation; other allocations stay unconstrained."""
    rng = random.Random(seed)
    sites = (RAW, OTHER, X, Y, Z)
    stock = {lot: [0, 0] for lot in sites}
    events = []
    def bands(n, marked):
        return (rng.randint(0, marked), rng.randint(marked, n))
    for at, lot, units in ((1, RAW, 3), (2, OTHER, 3), (3, X, 2)):
        marks = rng.randint(0, units)
        stock[lot] = [units, marks]
        events.append(receipt(at, lot, units, bands(units, marks)))
    for at in range(4, 9):
        available = [lot for lot in sites if stock[lot][0]]
        ins, total, marked = [], 0, 0
        for lot in rng.sample(available, min(2, len(available))):
            n, m = stock[lot]
            take = rng.randint(1, min(3, n))
            kept = rng.randint(max(0, take - (n - m)), min(m, take))
            ins.append(row(lot, take, bands(take, kept) if rng.randrange(2) else None))
            stock[lot] = [n - take, m - kept]
            total += take
            marked += kept
        loss = rng.randint(0, 1) if total > 1 else 0
        waste = rng.randint(max(0, marked - (total-loss)), min(loss, marked))
        pieces = total - loss
        pool = marked - waste
        destinations = rng.sample(sites, min(2, pieces))
        first = rng.randint(1, pieces-1) if len(destinations) == 2 else pieces
        outs = []
        for dest, n in zip(destinations, (first, pieces-first)):
            m = rng.randint(max(0, pool - (pieces-n)), min(pool, n))
            outs.append(row(dest, n, bands(n, m) if rng.randrange(2) else None))
            stock[dest][0] += n
            stock[dest][1] += m
            pieces -= n
            pool -= m
        events.append(mix(at, ins, outs, loss, bands(loss, waste)))
    return events


def origin_small_imports_match_every_possible_integer_allocation(s):
    """三份留有逐件实物见证的交接簿，各取三个时点与不同联报货物。可取的最小、最大件数须与穷举相同。"""
    tenant = merchant(s)
    for seed in (9183, 50737, 11329):
        book = "交接-" + str(seed)
        events = sampled_manifest(seed)
        load_ledger(s, tenant, book, [(f"单{i}", None, event) for i, event in enumerate(events)])
        for end in (4, 6, 8):
            lots = {tuple(e["output"]["lot"]) for e in events[:end] if e["kind"] == "receipt"}
            for event in events[:end]:
                lots.update(tuple(r["lot"]) for r in event.get("outputs", []))
            ordered = sorted(lots)
            selections = [ordered[:1], ordered[::2], ordered[-2:], ordered]
            for i, selection in enumerate(selections):
                expected = possibilities(events[:end], selection)
                assert expected is not None, (seed, end, selection)
                check_range(s, tenant, query(book, selection, end, (i + 1) % 4),
                            len(events), expected, station=i % 2)


CASES = (
    origin_whole_piece_bounds_control_certificate_thresholds,
    origin_joint_boxes_cannot_both_claim_the_same_pieces,
    origin_repacked_lots_keep_shared_ancestry_and_leftovers,
    origin_bounded_draw_and_recorded_waste_constrain_the_manifest,
    origin_later_tally_changes_the_bound_of_an_untouched_sibling,
    origin_stock_and_origin_must_exist_before_withdrawal,
    origin_contradictory_mark_tallies_have_no_legal_allocation,
    origin_site_owns_the_external_lot_and_empty_lots_stay_identifiable,
    origin_corrections_replace_before_applying_the_work_cutoff,
    origin_equal_work_numbers_keep_the_first_slip_order,
    origin_amended_slip_replays_its_first_acknowledgement,
    origin_two_desks_correct_one_predecessor_once,
    origin_appendix_uses_the_seal_clock_between_draft_and_print,
    origin_old_certificate_survives_new_paper_and_counter_restart,
    origin_only_proven_goods_can_occupy_a_certificate_number,
    origin_empty_cutoff_cannot_import_another_trace_or_tenant,
    origin_bulk_repacking_scales_by_pieces_without_rounding,
    origin_small_imports_match_every_possible_integer_allocation,
)
