"""Counter receipts and reconstructed mutual-fund positions after handovers."""
import json
import sqlite3
from contextlib import closing

from claim_fixture import call, fields, observe, opening


def credit(amount, until):
    return {"kind": "credit", "amount": str(amount), "until": until}


def charge(amount):
    return {"kind": "charge", "amount": str(amount)}


def refund(source, amount):
    return {"kind": "return", "amount": str(amount), "charge": source}


def signed(notice, day, entry, replaces=None):
    return notice, day, replaces, entry


def handover(s, tenant, fund, papers):
    # Counters inherit the accepted slips themselves, without any reconstructed daily totals.
    values = [(tenant, fund, i, name, day, parent, json.dumps(entry, ensure_ascii=True, indent=2))
              for i, (name, day, parent, entry) in enumerate(papers, 1)]
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executemany("INSERT INTO fund_paper(tenant,fund,seq,notice,day,replaces,entry) VALUES(?,?,?,?,?,?,?)",
                       values)


def credit_row(name, face, spent, available, expired):
    return {"credit": name, "face": str(face), "spent": str(spent), "available": str(available),
            "expired": str(expired)}


def charge_row(name, face, returned, uncovered, *layers):
    return {"charge": name, "face": str(face), "returned": str(returned), "uncovered": str(uncovered),
            "allocations": [{"credit": layer, "amount": str(amount)} for layer, amount in layers]}


def view(s, tenant, fund, day, known, credits, charges, stage, *, latest=False, station=0):
    totals = {"available": sum(int(c["available"]) for c in credits), "expired": sum(int(c["expired"]) for c in credits),
              "uncovered": sum(int(c["uncovered"]) for c in charges)}
    expected = {"fund": fund, "known": known, "through": day, "credits": credits, "charges": charges,
                **{name: str(total) for name, total in totals.items()}}
    cut = {} if latest else {"known": known}
    call(s, tenant, "fund-statement", stage, expected, station=station, exact=True, fund=fund, through=day, **cut)


def write_note(s, tenant, fund, notice, base, day, entry, stage, *, replaces=None, known=None, error=None,
               status=200, station=0, wire="v3"):
    expected = {"error": error} if error else {"fund": fund, "notice": notice, "known": known}
    other = {"replaces": replaces} if replaces is not None else {}
    return call(s, tenant, "fund-note", stage, expected, status=status, station=station, wire=wire, exact=True,
                fund=fund, notice=notice, base=base, day=day, entry=entry, **other)


def fund_two_clocks_keep_the_effective_leaf_for_every_root(s):
    tenant, fund = "互助金·收件时点", "马尾航线"
    opening(s, tenant)
    handover(s, tenant, fund, [
        signed("原缴", 10, credit(70, 40)), signed("首笔", 12, charge(55)),
        signed("退回", 17, refund("首笔", 15)),
        signed("新到款日", 14, credit(80, 40), "原缴"),
        signed("重查原票", 9, credit(50, 15), "新到款日"),
        signed("先期用款", 8, charge(50), "首笔"),
    ])
    view(s, tenant, fund, 17, 0, [], [], "尚未收件时重印一张空表")
    view(s, tenant, fund, 17, 3, [credit_row("原缴", 70, 40, 30, 0)],
         [charge_row("首笔", 55, 15, 0, ("原缴", 40))], "第三张收条以前无人更正")
    view(s, tenant, fund, 12, 4, [], [charge_row("首笔", 55, 0, 55)],
         "已知到款移至次日，原日期上不能复活旧缴单", station=1)
    view(s, tenant, fund, 17, 4, [credit_row("原缴", 80, 0, 80, 0)],
         [charge_row("首笔", 55, 15, 40)], "晚于用款的到款仍属未花余额")
    view(s, tenant, fund, 17, 5, [credit_row("原缴", 50, 40, 0, 10)],
         [charge_row("首笔", 55, 15, 0, ("原缴", 40))], "再更正到款日后用原号重算过期退回")
    view(s, tenant, fund, 17, 6, [credit_row("原缴", 50, 0, 0, 50)],
         [charge_row("首笔", 50, 15, 35)], "调动用款日期只影响这一版及以后的账", latest=True, station=1)
    call(s, tenant, "fund-statement", "请求尚未收到的基金时点", {"error":"fund_cut"},
         status=409, fund=fund, through=17, known=7)


def fund_tranches_keep_expiration_and_first_filing_priority(s):
    tenant, fund = "互助金·兑付次序", "余姚保户"
    opening(s, tenant)
    large = 10**29
    handover(s, tenant, fund, [
        signed("长层", 2, credit(large + 27, 70)), signed("先收同日", 2, credit(8, 20)),
        signed("𐀀旧号", 2, credit(12, 20)), signed("0003", 2, credit(9, 20)),
        signed("急用款", 1, credit(100, 5)), signed("激活日", 5, charge(103)),
        signed("末日", 20, charge(21)), signed("第二天", 21, charge(large + 31)),
        signed("改面额", 2, credit(15, 20), "𐀀旧号"),
    ])
    first = charge_row("激活日", 103, 0, 0, ("急用款", 100), ("先收同日", 3))
    second = charge_row("末日", 21, 0, 0, ("先收同日", 5), ("𐀀旧号", 15), ("0003", 1))
    unchanged = [credit_row("先收同日", 8, 8, 0, 0), credit_row("𐀀旧号", 15, 15, 0, 0)]
    view(s, tenant, fund, 20, 9, [credit_row("急用款", 100, 100, 0, 0),
         credit_row("长层", large + 27, 0, large + 27, 0), *unchanged, credit_row("0003", 9, 1, 8, 0)],
         [first, second], "到期当天还能用；更正后的同到期层依原收件次序", station=1)
    view(s, tenant, fund, 21, 9, [credit_row("急用款", 100, 100, 0, 0),
         credit_row("长层", large + 27, large + 27, 0, 0), *unchanged, credit_row("0003", 9, 1, 0, 8)],
         [first, second, charge_row("第二天", large + 31, 0, 4, ("长层", large + 27))],
         "跨过到期日后，三十位面额的最后四分也要对回原单")


def fund_each_partial_return_unwinds_its_own_spending_layers(s):
    tenant, fund = "互助金·归还垫付层", "泉州箱保"
    opening(s, tenant)
    handover(s, tenant, fund, [
        signed("近", 1, credit(30, 4)), signed("中", 1, credit(50, 10)),
        signed("远", 1, credit(40, 30)), signed("甲用", 3, charge(145)), signed("乙用", 3, charge(5)),
        signed("头次退", 4, refund("甲用", 20)), signed("二次退", 6, refund("甲用", 35)),
        signed("丙用", 7, charge(20)), signed("三次退", 12, refund("甲用", 49)),
        signed("丁用", 13, charge(25)),
    ])
    view(s, tenant, fund, 6, 10, [credit_row("近", 30, 30, 0, 0), credit_row("中", 50, 50, 0, 0),
         credit_row("远", 40, 10, 30, 0)], [charge_row("甲用", 145, 55, 0, ("近", 30), ("中", 50), ("远", 10)),
         charge_row("乙用", 5, 0, 5)], "前两次退回合计先抵未垫付部分，剩款回最后动用的一层")
    view(s, tenant, fund, 13, 10, [credit_row("近", 30, 30, 0, 0), credit_row("中", 50, 11, 0, 39),
         credit_row("远", 40, 40, 0, 0)], [charge_row("甲用", 145, 104, 0, ("近", 30), ("中", 11)),
         charge_row("乙用", 5, 0, 5), charge_row("丙用", 20, 0, 0, ("远", 20)),
         charge_row("丁用", 25, 0, 5, ("远", 20))],
         "已经转垫他单的金额与后来退回的过期层仍须分别认领", station=1)


def fund_return_and_new_loss_on_one_day_keep_separate_owners(s):
    tenant = "互助金·同日排队"
    opening(s, tenant)
    common = [signed("快到期", 1, credit(30, 5)), signed("昨损", 2, charge(50)),
              signed("迟到款", 3, credit(25, 12))]
    returned, loss = signed("返还", 4, refund("昨损", 35)), signed("今损", 4, charge(27))
    later = signed("补款", 6, credit(8, 20))
    for fund, slips, spent, expires, new_uncovered, allocations in (
        ("先归还", (returned, loss), 12, 0, 0, (("快到期", 15), ("迟到款", 12))),
        ("先用款", (loss, returned), 25, 15, 2, (("迟到款", 25),)),
    ):
        handover(s, tenant, fund, [*common, *slips, later])
        view(s, tenant, fund, 6, 6, [credit_row("快到期", 30, 30 - expires, 0, expires),
             credit_row("迟到款", 25, spent, 25 - spent, 0), credit_row("补款", 8, 0, 8, 0)],
             [charge_row("昨损", 50, 35, 0, ("快到期", 15)),
              charge_row("今损", 27, 0, new_uncovered, *allocations)],
             "两册累计来款和损失相同，当日谁先归还决定谁能使用那层钱", latest=True, station=1)


def fund_correction_cannot_leave_later_returns_unfunded(s):
    tenant, fund = "互助金·更正拒单", "井岸"
    opening(s, tenant)
    handover(s, tenant, fund, [
        signed("久期层", 4, credit(200, 99)), signed("原扣款", 6, charge(65)),
        signed("初退", 14, refund("原扣款", 20)), signed("次退", 24, refund("原扣款", 22)),
        signed("别笔", 20, charge(10)),
    ])
    for day, entry, predecessor, stage in (
        (6, charge(40), "原扣款", "新面额只够第一笔退款，另一笔已收的晚日退款也须核对"),
        (15, charge(65), "原扣款", "改日后初次退发生在原用款之前"),
        (14, refund("原扣款", 45), "初退", "调整首笔退款会使末笔累计超退"),
    ):
        write_note(s, tenant, fund, "重办", 5, day, entry, stage, replaces=predecessor,
                   status=409, error="fund_history", station=1)
    view(s, tenant, fund, 30, 5, [credit_row("久期层", 200, 33, 167, 0)],
         [charge_row("原扣款", 65, 42, 0, ("久期层", 23)), charge_row("别笔", 10, 0, 0, ("久期层", 10))],
         "退回过的三次申请都没留下收文位置", latest=True)
    write_note(s, tenant, fund, "重办", 5, 5, charge(45), "改妥后仍用被退回的号", replaces="原扣款", known=6)
    write_note(s, tenant, fund, "末退", 6, 30, refund("重办", 3), "即使刚更正也应持原用款号退款",
               status=409, error="fund_history")
    write_note(s, tenant, fund, "末退", 6, 30, refund("原扣款", 3), "恢复原号后收齐最后三分", known=7)
    view(s, tenant, fund, 30, 7, [credit_row("久期层", 200, 10, 190, 0)],
         [charge_row("原扣款", 45, 45, 0), charge_row("别笔", 10, 0, 0, ("久期层", 10))],
         "全部退完的原单保留，分层净占用归零")


def fund_receipt_replays_its_semantics_even_after_being_corrected(s):
    tenant, fund = "互助金·旧库认件", "沈家门"
    opening(s, tenant)
    handover(s, tenant, fund, [
        signed("001", 2, credit(10, 24)), signed("先付", 2, charge(5)),
        signed("改件", 3, credit(12, 30), "001"), signed("退1", 5, refund("先付", 1)),
        signed("别付", 4, charge(1)),
    ])
    write_note(s, tenant, fund, "001", 9007199254740991, 2, {"until":24,"amount":"10","kind":"credit"},
               "换字段顺序和合法基础位重送第一张交接收条", known=1, station=1, wire="v1")
    write_note(s, tenant, fund, "改件", 0, 4, credit(12, 30), "改的是工作日，同号不能认原件",
               replaces="001", status=409, error="fund_conflict")
    write_note(s, tenant, fund, "改件", 0, 3, credit(12, 30), "省掉前件改变了已受理业务",
               status=409, error="fund_conflict")
    invalid_entries = [dict(credit(12, 30), amount="012"), dict(credit(12, 30), amount="1"*31),
                       dict(credit(12, 30), until=True), dict(credit(12, 30), tariff="旧栏")]
    for invalid in invalid_entries:
        write_note(s, tenant, fund, "改件", 0, 3, invalid, "错误的业务字段先退给经手人",
                   replaces="001", status=422, error="fund_invalid")
    for base, predecessor, entry, expected in (
        (4, "无此缴单", credit(12, 30), "fund_stale"),
        (5, "001", credit(12, 30), "fund_conflict"),
        (5, "退1", refund("别付", 1), "fund_conflict"),
        (5, "别付", credit(12, 30), "fund_conflict"),
    ):
        write_note(s, tenant, fund, "待办", base, 6, entry, "更正应接当前前件，保留种类和退款对象",
                   replaces=predecessor, status=409, error=expected)
    write_note(s, tenant, fund, "待办", 5, 3, credit(13, 30), "退件不占号，转到另一柜补交",
               replaces="改件", known=6, wire="v2", station=1)
    write_note(s, tenant, fund, "改件", 6, 3, credit(12, 30), "已被再次替换的旧更正仍可取首次回执",
               replaces="001", known=3)


def fund_competing_amendments_preserve_one_lineage_per_book(s):
    tenant, fund = "互助金·抢收前件", "专款-009"
    opening(s, tenant)
    handover(s, tenant, fund, [signed("根单", 1, credit(50, 30)), signed("用款", 2, charge(10))])
    names = ("东柜", "西柜")
    amounts = (31, 47)
    calls = [("fund-note", {"tenant":tenant,"fund":fund,"notice":name,"base":2,"day":1,
                            "replaces":"根单","entry":credit(amount,30)}, "v3", i)
             for i, (name,amount) in enumerate(zip(names, amounts))]
    replies = s.simultaneous(calls)
    fields("fund-note", "两个柜台同时更正一张底票", (), sorted(code for code,_ in replies), [200,409])
    winner = next(i for i, (status,_) in enumerate(replies) if status == 200)
    other = 1 - winner
    observe("fund-note", "第一份收件回执", replies[winner], {"fund":fund,"notice":names[winner],"known":3}, exact=True)
    observe("fund-note", "另一柜仍持旧基础", replies[other], {"error":"fund_stale"}, status=409)
    write_note(s, tenant, fund, names[other], 3, 1, credit(amounts[other],30),
               "换新基础再投，原来的根单已经被更正", replaces="根单", status=409,error="fund_conflict")
    write_note(s, tenant, fund, names[other], 3, 1, credit(amounts[other],30),
               "改接刚受理的更正可沿用被退的号码", replaces=names[winner], known=4)
    content = {"tenant":tenant,"fund":fund,"notice":"交班副联","base":4,"day":3,
               "entry":refund("用款",3)}
    duplicates = s.simultaneous([("fund-note", content, "v3", i) for i in range(2)])
    for result in duplicates:
        observe("fund-note", "同件跨柜同时重送皆认首份", result, {"fund":fund,"notice":"交班副联","known":5}, exact=True)
    s.restart(1)
    view(s, tenant, fund, 3, 3, [credit_row("根单", amounts[winner], 10, amounts[winner]-10, 0)],
         [charge_row("用款",10,0,0,("根单",10))], "旧同日收文重启后仍只有胜者那份面额", station=1)
    view(s, tenant, fund, 3, 5, [credit_row("根单", amounts[other], 7, amounts[other]-7, 0)],
         [charge_row("用款",10,3,0,("根单",7))], "历史更正和重复退件没有多扣或多退", latest=True)
    second_merchant = "互助金·另家保户"
    opening(s, second_merchant)
    for owner, book in ((second_merchant, fund), (tenant, "专款-9")):
        write_note(s, owner, book, names[winner], 0, 1, credit(6,1), "跨商户、跨基金均可独立收同号", known=1)
        view(s, owner, book, 2, 1, [credit_row(names[winner],6,0,0,6)], [], "查看各自相互独立的到期额")


CASES = (
    fund_two_clocks_keep_the_effective_leaf_for_every_root,
    fund_tranches_keep_expiration_and_first_filing_priority,
    fund_each_partial_return_unwinds_its_own_spending_layers,
    fund_return_and_new_loss_on_one_day_keep_separate_owners,
    fund_correction_cannot_leave_later_returns_unfunded,
    fund_receipt_replays_its_semantics_even_after_being_corrected,
    fund_competing_amendments_preserve_one_lineage_per_book,
)
