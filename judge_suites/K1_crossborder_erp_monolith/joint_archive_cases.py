"""Black-box handover for the joint-claim file and its fund journal."""
import json
import sqlite3
from contextlib import closing

from claim_fixture import (
    FIRST, LOT_A, LOT_B, VOUCHER, amount, archive_form, bank_sources, call, cost, cover, fields,
    form, observe, opening, origin_slips, pair_form, paired_handover, shipment,
)
from origin_quality_cases import receipt as lot_receipt


FUND = "召回互助金"
DOSSIER = "拆分到货/联办"
CUT = {"origin": 3, "cost": 2, "bank": 1}
SINGLE = "库损单"
LINE = "尾箱"


def member(claim=SINGLE, version=1, weight=1):
    return {"claim": claim, "version": version, "weight": weight}


def tagged(claim, row):
    return {"claim": claim, **row}


def single_form(*, insured=False, ticket="采购乙"):
    policies = [cover(VOUCHER, LINE)] if insured else []
    return form([shipment(LINE, LOT_B, ticket)], policies)


def single_sources(service, tenant):
    paired_handover(service, tenant, with_form=False)
    archive_form(service, tenant, SINGLE, 1, FIRST, single_form())


def one_box(*, insured=False, face=100, cut=CUT):
    applied = min(40, face) if insured else 0
    return {"cut": dict(cut), "low": "0", "high": str(face - applied),
            "lower": [tagged(SINGLE, amount(LINE, 0, 0))],
            "upper": [tagged(SINGLE, amount(LINE, 1, face, applied))]}


def credit(face, until):
    return {"kind": "credit", "amount": str(face), "until": until}


def charge(face):
    return {"kind": "charge", "amount": str(face)}


def returned(root, face):
    return {"kind": "return", "charge": root, "amount": str(face)}


def debit(root, face, used=(), *, unpaid=0, back=0):
    return {"charge": root, "face": str(face), "returned": str(back), "uncovered": str(unpaid),
            "allocations": [{"credit": key, "amount": str(value)} for key, value in used]}


def application(edition, posting, *, previous=None, base=0, day=7, members=None, cut=CUT,
                file=DOSSIER, fund=FUND):
    return {"fund": fund, "file": file, "edition": edition, "previous": previous, "posting": posting,
            "base": base, "day": day, "members": [member()] if members is None else members, "cut": dict(cut)}


def stamped(request, known, quote, item):
    return {k: request[k] for k in ("fund", "file", "edition", "previous", "posting", "day")} | {
        "known": known, "quote": quote, "charge": item}


def old_json(value):
    # Old workstations varied JSON whitespace, escaping and object key order.
    return json.dumps(value, ensure_ascii=True, sort_keys=True, indent=1)


def import_papers(service, tenant, notes, *, start=1, fund=FUND):
    with closing(sqlite3.connect(service.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executemany("INSERT INTO fund_paper(tenant,fund,seq,notice,day,replaces,entry) VALUES(?,?,?,?,?,?,?)",
                       [(tenant, fund, number, name, day, prior, old_json(entry))
                        for number, (name, day, prior, entry) in enumerate(notes, start)])


def import_edition(service, tenant, request, receipt, *, ordinal=1, root=None):
    signed = {key: value for key, value in request.items() if key != "base"}
    with closing(sqlite3.connect(service.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("""INSERT INTO pool_archive(tenant,fund,file,edition,ordinal,posting,root_notice,request,receipt)
                      VALUES(?,?,?,?,?,?,?,?,?)""",
                   (tenant, request["fund"], request["file"], request["edition"], ordinal, request["posting"],
                    request["posting"] if root is None else root, old_json(signed), old_json(receipt)))


def settle(service, tenant, request, expected, stage, *, station=0, wire="v3", status=200):
    return call(service, tenant, "pool-close", stage, expected, status=status, station=station, wire=wire,
                exact=True, **request)


def copy_edition(service, tenant, request, expected, stage, *, station=0, status=200):
    key = {name: request[name] for name in ("fund", "file", "edition")}
    return call(service, tenant, "pool-copy", stage, expected, station=station, status=status, exact=True, **key)


def ordinary(service, tenant, name, base, day, entry, stage, *, replaces=None, station=0, wire="v3", fund=FUND,
             error=None):
    body = {"fund": fund, "notice": name, "base": base, "day": day, "entry": entry}
    if replaces is not None:
        body["replaces"] = replaces
    expected = {"error": error} if error else {"fund": fund, "notice": name, "known": base + 1}
    return call(service, tenant, "fund-note", stage, expected, exact=True, status=409 if error else 200,
                station=station, wire=wire, **body)


def statement(service, tenant, through, expected, stage, *, station=0, known=None, fund=FUND):
    dated = {} if known is None else {"known": known}
    return call(service, tenant, "fund-statement", stage, expected, station=station,
                fund=fund, through=through, **dated)


def pool_signed_quote_and_first_fund_draw_form_one_receipt(s):
    t = "联办/两家共保到柜"
    paired_handover(s, t, with_form=False)
    for name, target in (("Z", "A"), ("A", "B")):
        call(s, t, "recall-file", "柜台实际收齐成员的签约单", {"claim": name, "notice": FIRST, "version": 1},
             claim=name, notice=FIRST, base=0, **pair_form(target))
    ordinary(s, t, "短期赔款", 0, 2, credit(25, 5), "第一张资金联入账", wire="v1")
    ordinary(s, t, "补贴", 1, 4, credit(20, 7), "第二张资金联换柜入账", wire="v2", station=1)

    # Exactly one recalled unit in A or B. The shared 40-face voucher pays Z:A (10) or A:B (40).
    expected_quote = {
        "cut": CUT, "low": "30", "high": "60",
        "lower": [tagged("A", amount("A", 1, 30)), tagged("A", amount("B", 0, 0)),
                  tagged("Z", amount("A", 1, 10, 10)), tagged("Z", amount("B", 0, 0))],
        "upper": [tagged("A", amount("A", 0, 0)), tagged("A", amount("B", 1, 75, 40)),
                  tagged("Z", amount("A", 0, 0)), tagged("Z", amount("B", 1, 25))],
    }
    members = [member("Z"), member("A", weight=3)]
    request = application("首张", "根款", day=5, base=2, members=members)
    spent = debit("根款", 60, [("短期赔款", 25), ("补贴", 20)], unpaid=15)
    settle(s, t, request, stamped(request, 3, expected_quote, spent), "共同亏损按高端入账并附当日分摊", wire="v1")
    ordinary(s, t, "退给原卷", 3, 6, returned("根款", 18), "实际退款追到这份卷的原扣款", station=1)
    statement(s, t, 6, {"known": 4, "available": "3", "expired": "0", "uncovered": "0",
                         "charges": [debit("根款", 60, [("短期赔款", 25), ("补贴", 17)], back=18)]},
              "基金只收一笔合法高端并保留签卷后的退款")
    copy_edition(s, t, request, stamped(request, 3, expected_quote, spent), "基金发生退款后签卷仍印首次分摊")

    # The counter can type 30 digits on a single purchase invoice; two invoices exceed that width.
    wide = "联办/多票合计位数"
    opening(s, wide)
    bank_sources(s, wide)
    origin_slips(s, wide, [("E批整收", lot_receipt(1, LOT_A, 1, (1, 1))),
                            ("W批整收", lot_receipt(1, LOT_B, 1, (1, 1)))])
    price = 10**30 - 1
    for index, (name, lot) in enumerate((("E案", LOT_A), ("W案", LOT_B)), 1):
        cost(s, wide, index, "receive", name, warehouse=lot[0], units=1, minor=str(price))
        content = form([shipment("行", lot, name)])
        call(s, wide, "recall-file", "两张合法采购票分别归档", {"claim": name, "version": 1},
             claim=name, notice=FIRST, base=0, **content)
    rows = [tagged(name, amount("行", 1, price)) for name in ("E案", "W案")]
    wide_cut = {"origin": 2, "cost": 2, "bank": 1}
    value = str(2 * price)
    quote = {"cut": wide_cut, "low": value, "high": value, "lower": rows, "upper": rows}
    paper = application("大单合计", "两票原额", day=1, members=[member("E案"), member("W案")], cut=wide_cut)
    settled = debit("两票原额", 2 * price, unpaid=2 * price)
    settle(s, wide, paper, stamped(paper, 1, quote, settled), "多张合法采购票的合计原数入账")
    statement(s, wide, 1, {"known": 1, "uncovered": value, "charges": [settled]}, "大额封卷对到同号扣款")


def pool_replacement_redates_the_original_debit_and_other_files(s):
    t = "联办/改期后重排原资金"
    single_sources(s, t)
    import_papers(s, t, [
        ("短拨", 1, None, credit(80, 8)), ("长拨", 1, None, credit(60, 15)),
        ("其他案件", 5, None, charge(70)), ("原扣", 7, None, charge(100)),
        ("原卷退款", 9, None, returned("原扣", 20)),
    ])
    first = application("首件", "原扣", base=3)
    original = stamped(first, 4, one_box(), debit("原扣", 100, [("短拨", 10), ("长拨", 60)], unpaid=30))
    import_edition(s, t, first, original)
    archive_form(s, t, SINGLE, 2, "让赔款投这箱", single_form(insured=True))
    members = [member(version=2)]
    new = application("改价并提前", "替单二", previous="首件", base=5, day=4, members=members)
    quote = one_box(insured=True)
    second = stamped(new, 6, quote, debit("原扣", 60, [("短拨", 60)]))
    settle(s, t, new, second, "补卷按新日全额替原扣，在另一案前占回短拨款", station=1)
    statement(s, t, 9, {"known": 6, "available": "10", "expired": "20", "uncovered": "0",
                         "charges": [debit("原扣", 60, [("短拨", 40)], back=20),
                                     debit("其他案件", 70, [("短拨", 20), ("长拨", 50)])]},
              "根号退款和另一案分摊随补卷重排")
    statement(s, t, 9, {"known": 5, "available": "0", "expired": "0", "uncovered": "10",
                         "charges": [debit("其他案件", 70, [("短拨", 70)]),
                                     debit("原扣", 100, [("短拨", 10), ("长拨", 60)], unpaid=10, back=20)]},
              "前一收文截止仍走原来的扣款顺序", known=5)
    last = application("二次换期", "替单三", previous=new["edition"], base=6, day=6, members=members)
    settle(s, t, last, stamped(last, 7, quote, debit("原扣", 60, [("短拨", 10), ("长拨", 50)])),
           "第三封接上第二张收文，基金仍只有首次扣款")
    copy_edition(s, t, new, second, "再次改期后第二封仍有原先的分摊")


def pool_failed_replacement_releases_both_registers_for_resubmission(s):
    t = "联办/已退货的补卷"
    single_sources(s, t)
    import_papers(s, t, [("保证金", 1, None, credit(150, 25)), ("原扣", 5, None, charge(100)),
                          ("已退七五", 11, None, returned("原扣", 75))])
    first = application("报损原卷", "原扣", base=1, day=5)
    original = stamped(first, 2, one_box(), debit("原扣", 100, [("保证金", 100)]))
    import_edition(s, t, first, original)
    archive_form(s, t, SINGLE, 2, "补绑银行到款", single_form(insured=True))
    retry = application("补报", "扣款新号", previous="报损原卷", base=3, day=8, members=[member(version=2)])
    settle(s, t, retry, {"error": "fund_history"}, "单看签卷日足额，但以后办过的退款已经超过新面额",
           status=409)
    copy_edition(s, t, retry, {"error": "pool_missing"}, "另一柜看不到被拒收的版", station=1, status=404)
    statement(s, t, 11, {"known": 3, "available": "125",
                          "charges": [debit("原扣", 100, [("保证金", 25)], back=75)]},
              "退卷后保留原来的基金收文和分摊", station=1)
    ordinary(s, t, "退数订正", 3, 11, returned("原扣", 40), "更正实际可退数", replaces="已退七五")
    retry["base"] = 4
    settle(s, t, {**retry, "day": 15}, {"error": "fund_history"},
           "改日后先出现退款也不能提前占号", station=1, status=409)
    expected = stamped(retry, 5, one_box(insured=True), debit("原扣", 60, [("保证金", 60)]))
    settle(s, t, retry, expected, "同卷号和原预填收文号补齐后再次办理")
    statement(s, t, 11, {"known": 5, "available": "130", "charges": [
        debit("原扣", 60, [("保证金", 20)], back=40)]}, "补卷扣款与改过的退款仍是一条根链")
    copy_edition(s, t, first, original, "两次拒件没有回写已经封存的首次回执")


def pool_archived_agreement_replays_by_signed_identity_before_any_live_check(s):
    t = "联办/两柜原签请求"
    paired_handover(s, t, with_form=False)
    for name in ("A", "Z"):
        archive_form(s, t, name, 1, FIRST, single_form())
    originals = [member("Z", weight=1), member("A", weight=3)]
    first = application("002", "0002", day=7, members=originals)
    lo = [tagged(name, amount(LINE, 0, 0)) for name in ("A", "Z")]
    hi = [tagged("A", amount(LINE, 1, 75)), tagged("Z", amount(LINE, 1, 25))]
    quote = {"cut": CUT, "low": "0", "high": "100", "lower": lo, "upper": hi}
    original = stamped(first, 1, quote, debit("0002", 100, unpaid=100))
    import_papers(s, t, [("0002", 7, None, charge(100)), ("追溯拨款", 1, None, credit(90, 10))])
    import_edition(s, t, first, original)
    archive_form(s, t, "A", 2, "重新指定赔款", single_form(insured=True))
    cost(s, t, 3, "receive", "后到采购", warehouse="W", units=1, minor="9")
    s.restart(1)
    statement(s, t, 7, {"known": 2, "charges": [debit("0002", 100, [("追溯拨款", 90)], unpaid=10)]},
              "交班后基金已按晚收的旧日拨款重算", station=1)
    copy_edition(s, t, first, original, "重启后单看原封，不把后来知道的资金写回去", station=1)
    equivalent = {**first, "base": 9007199254740991,
                  "members": [dict(reversed(tuple(x.items()))) for x in originals],
                  "cut": dict(reversed(tuple(CUT.items())))}
    settle(s, t, equivalent, original, "老柜译入的同一签件不受新基础位置和 JSON 键排列影响", wire="v1")
    variants = [{"members": originals[::-1]}, {"members": [member("Z", weight=2), member("A", weight=6)]},
                {"day": 6}, {"posting": "2"}, {"previous": "更早的签件"}, {"cut": dict(CUT, cost=3)}]
    for changed in variants:
        settle(s, t, {**equivalent, **changed}, {"error": "pool_conflict"},
               "同一版号换了签办内容，即使原有基金基础已过时仍要指出卷号冲突", station=1, status=409)
    settle(s, t, {**equivalent, "members": [member("Z", weight=True), member("A", weight=3)]},
           {"error": "pool_invalid"}, "格式不合的签件不能冒作同一原件", status=422)
    copy_edition(s, t, {**first, "edition": "2"}, {"error": "pool_missing"}, "未归档版号保留前导零边界", status=404)
    statement(s, t, 20, {"known": 2}, "查询、重送和退件都没有新基金收文")


def pool_owned_posting_numbers_survive_replacement_and_keep_their_scope(s):
    t = "联办/基金登记归属"
    single_sources(s, t)
    first = application("一", "01", base=1, day=4)
    second = application("二", "02", previous="一", base=2, day=7)
    import_papers(s, t, [("拨款", 1, None, credit(160, 15)), ("01", 4, None, charge(100)),
                          ("02", 7, "01", charge(100))])
    receipt = debit("01", 100, [("拨款", 100)])
    import_edition(s, t, first, stamped(first, 2, one_box(), receipt))
    import_edition(s, t, second, stamped(second, 3, one_box(), receipt), ordinal=2, root="01")
    for name, prior, day, base in (("01", None, 4, 1), ("02", "01", 7, 2),
                                   ("裸改单", "01", 6, 0), ("裸改单", "02", 6, 3)):
        ordinary(s, t, name, base, day, charge(100), "普通柜台对已接替的受控收文仍须转交卷宗",
                 replaces=prior, station=1, error="fund_controlled")
    ordinary(s, t, "对原款退款", 3, 8, returned("01", 12), "普通退款可点受控原扣款", station=1)
    for used in ("01", "02", "拨款", "对原款退款"):
        bad = application("另一本卷的首封", used, base=4, file="隔箱")
        settle(s, t, bad, {"error": "pool_posting"}, "本基金已收过的普通或受控号都不能给另一卷",
               status=409)
    other = {**first, "fund": "异地基金", "base": 0}
    copy_edition(s, t, other, {"error": "pool_missing"}, "各基金可独自持有同名卷和收文号", status=404)
    settle(s, t, other, stamped(other, 1, one_box(), debit("01", 100, unpaid=100)),
           "另一基金首次使用相同卷名、版名及受控收文号", wire="v2")
    statement(s, t, 8, {"known": 4, "available": "72", "charges": [
        debit("01", 100, [("拨款", 88)], back=12)]}, "原基金只留自己这一笔和退款")


def pool_competing_editions_and_ordinary_receipts_share_one_fund_position(s):
    t = "联办/同基金两柜交班"
    single_sources(s, t)
    first = application("首封", "扣款根", base=1, day=4)
    base_charge = debit("扣款根", 100, [("外拨", 100)])
    import_papers(s, t, [("外拨", 1, None, credit(150, 15)), ("扣款根", 4, None, charge(100))])
    import_edition(s, t, first, stamped(first, 2, one_box(), base_charge))
    options = [application("东柜", "东收文", previous=first["edition"], base=2, day=7),
               application("西柜", "西收文", previous=first["edition"], base=2, day=3)]
    together = [("pool-close", {"tenant": t, **req}, "v3", i) for i, req in enumerate(options)]
    replies = s.simultaneous(together)
    fields("pool-close", "两种不同补卷不能同时接在同一前卷和基金基础上", (),
           sorted(code for code, _ in replies), [200, 409])
    winner = next(i for i, (code, _) in enumerate(replies) if code == 200)
    losing = 1 - winner
    for i, req in enumerate(options):
        expected = stamped(req, 3, one_box(), base_charge) if i == winner else {"error": "pool_stale"}
        observe("pool-close", "跨柜只留下签妥的一份", replies[i], expected,
                status=200 if i == winner else 409, exact=True)
    retry = {**options[losing], "base": 3}
    settle(s, t, retry, {"error": "pool_stale"}, "只补基金基础而未接上新卷也不能入账", status=409)
    retry["previous"] = options[winner]["edition"]
    duplicate = s.simultaneous([("pool-close", {"tenant": t, **retry}, version, i)
                                for i, version in enumerate(("v1", "v2"))])
    for result in duplicate:
        observe("pool-close", "两柜发同一份补好前驱的申请，各得同一张班次回单",
                result, stamped(retry, 4, one_box(), base_charge), exact=True)

    more = application("最后一期", "第三次替代", base=4, previous=retry["edition"], day=6)
    top_up = {"tenant": t, "fund": FUND, "notice": "同时增款", "base": 4, "day": 1,
              "entry": credit(35, 25)}
    ordinary_reply, sealed_reply = s.simultaneous([("fund-note", top_up, "v3", 0),
                                                  ("pool-close", {"tenant": t, **more}, "v2", 1)])
    fields("pool-close", "普通来单与签卷也共用一个基金收文位置", (),
           sorted([ordinary_reply[0], sealed_reply[0]]), [200, 409])
    if ordinary_reply[0] == 200:
        observe("fund-note", "普通来单先收到", ordinary_reply,
                {"fund": FUND, "notice": "同时增款", "known": 5}, exact=True)
        observe("pool-close", "基础过时的签卷退回", sealed_reply, {"error": "pool_stale"}, status=409)
        copy_edition(s, t, more, {"error": "pool_missing"}, "竞争失败没有留下末期卷", status=404)
        settle(s, t, {**more, "base": 5}, stamped(more, 6, one_box(), base_charge), "补基金基础后可用原号再封")
    else:
        observe("pool-close", "封卷先入基金", sealed_reply, stamped(more, 5, one_box(), base_charge), exact=True)
        observe("fund-note", "普通来单也要看到刚签妥的收文", ordinary_reply,
                {"error": "fund_stale"}, status=409)
        ordinary(s, t, "同时增款", 5, 1, credit(35, 25), "重送原资金单")
    statement(s, t, 10, {"known": 6, "available": "85", "charges": [base_charge]},
              "竞争与重送都没有再设一笔原款")


def pool_rejections_observe_source_head_before_number_and_number_before_appraisal(s):
    t = "联办/收文和证据的边界"
    single_sources(s, t)
    archive_form(s, t, SINGLE, 2, "采购票在途", single_form(ticket="补寄采购票"))
    import_papers(s, t, [("已收编号", 1, None, credit(20, 30))])
    request = application("需补票", "已收编号", base=1, day=7, members=[member(version=2)])
    for changes in ({"base": 0}, {"previous": "未曾封卷"}, {"members": [member(version=1)]},
                    {"cut": dict(CUT, origin=2)}, {"cut": dict(CUT, cost=1)}, {"cut": dict(CUT, bank=0)}):
        settle(s, t, {**request, **changes}, {"error": "pool_stale"}, "有旧头寸时先退回该份签件",
               status=409)
    settle(s, t, request, {"error": "pool_posting"}, "申请时点已齐，先指出已占用的基金收文号",
           status=409, station=1)
    unused = {**request, "posting": "备选号"}
    settle(s, t, unused, {"error": "recall_evidence"}, "用新号之后才核出在途的采购凭据", status=409)
    copy_edition(s, t, unused, {"error": "pool_missing"}, "缺票退件未占用版号", status=404)
    statement(s, t, 7, {"known": 1, "available": "20", "charges": []}, "退件均没有改变基金")
    cost(s, t, 3, "receive", "补寄采购票", warehouse="W", units=1, minor="90")
    cut = dict(CUT, cost=3)
    accepted = {**unused, "cut": cut}
    signed = stamped(accepted, 2, one_box(face=90, cut=cut), debit("备选号", 90, [("已收编号", 20)], unpaid=70))
    settle(s, t, accepted, signed, "补到原票后同一个版号和收文号能同时办妥", station=1)


CASES = (
    pool_signed_quote_and_first_fund_draw_form_one_receipt,
    pool_replacement_redates_the_original_debit_and_other_files,
    pool_failed_replacement_releases_both_registers_for_resubmission,
    pool_archived_agreement_replays_by_signed_identity_before_any_live_check,
    pool_owned_posting_numbers_survive_replacement_and_keep_their_scope,
    pool_competing_editions_and_ordinary_receipts_share_one_fund_position,
    pool_rejections_observe_source_head_before_number_and_number_before_appraisal,
)
