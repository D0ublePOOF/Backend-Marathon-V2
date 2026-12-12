"""Reserve evidence. Each determination starts with an accepted, historically importable form."""
import sqlite3
from contextlib import closing

from bank_quality_cases import TENANT as BANK_TENANT, install as install_bank_history
from claim_fixture import (
    BOOK, CLEAR, FIRST, LOT_A, LOT_B, PACKET, RAW, STATEMENT, VOUCHER, amount, archive_form,
    bank_sources, call, cost, cover, form, opening, origin_slips, pair_form, paired_handover,
    pair_mix, pair_quote, quotation, shipment,
)
from claim_oracle import quote_events
from origin_quality_cases import U, X, Y, Z, load_ledger, mix, nested_events, receipt, row


def reserve(s, t, claim, stage, expected, *, station=0, status=200, **options):
    return call(s, t, "report", stage, expected, station=station, status=status,
                report="recall_reserve", claim=claim, **options)


def claim_compensation_follows_the_designated_box(s):
    t = "索赔/同货异赔"
    _, cut, first = paired_handover(s, t, "指定甲")
    archive_form(s, t, "指定乙", 1, FIRST, pair_form("B"))
    second = pair_quote("指定乙", "B")
    for doc in (second, first):
        reserve(s, t, doc["claim"], "两箱共一件涉源品，已收40分只赔表内点名的一箱",
                {key: doc[key] for key in ("low", "high", "lower", "upper")}, cut=cut)


def claim_interior_packing_can_be_the_only_zero_loss(s):
    t, claim = "索赔/拆装中点", "八件四红"
    opening(s, t)
    bank_sources(s, t, [("甲赔", 20), ("乙赔", 60)])
    events = [receipt(1, RAW, 4, (4, 4)), receipt(2, CLEAR, 4, (0, 0)),
              mix(3, [row(RAW, 4), row(CLEAR, 4)], [row(LOT_A, 4), row(LOT_B, 4)])]
    origin_slips(s, t, [(str(i), event) for i, event in enumerate(events)])
    cost(s, t, 1, "receive", "甲货", warehouse="E", units=4, minor="40")
    cost(s, t, 2, "receive", "乙货", warehouse="W", units=4, minor="120")
    content = form([shipment("乙", LOT_B, "乙货", 4), shipment("甲", LOT_A, "甲货", 4)],
                   [cover("乙赔", "乙"), cover("甲赔", "甲")])
    archive_form(s, t, claim, 1, FIRST, content)
    # 乙 (U+4E59) sorts before 甲 (U+7532). Only the two-and-two packing clears both schedules.
    reserve(s, t, claim, "八件货实际有四件涉源，只有两箱各装两件时损失全额获赔",
            {"low": "0", "high": "60",
             "lower": [amount("乙", 2, 60, 60), amount("甲", 2, 20, 20)],
             "upper": [amount("乙", 4, 120, 60), amount("甲", 0, 0)]})


def claim_repacked_survivors_share_one_physical_witness(s):
    t, claim = "索赔/三次混装", "回到旧箱的余货"
    events = nested_events()
    opening(s, t, ("E", "出口", "转运"))
    bank_sources(s, t, [("共赔", 13), ("定赔", 8)])
    origin_slips(s, t, [(f"作业{i}", event) for i, event in enumerate(events)])
    rows = [shipment("折返", X, "出库位", 3, 2), shipment("细点", Z, "出库位", 2, 7),
            shipment("余箱", Y, "余货", 1), shipment("转运", U, "独立", 1, 2)]
    prices = {"出库位": (11, 71), "余货": (1, 31), "独立": (4, 49)}
    for seq, (ticket, (qty, total)) in enumerate(prices.items(), 1):
        wh = "转运" if ticket == "独立" else "出口"
        cost(s, t, seq, "receive", ticket, warehouse=wh, units=qty, minor=str(total))
    cut = {"origin": 5, "cost": 3, "bank": 1}
    schedules = [
        [cover("共赔", "转运", "余箱"), cover("定赔", "细点")],
        [cover("定赔", "折返", "余箱"), cover("共赔", "细点", "转运", "折返")],
    ]
    for version, schedule in enumerate(schedules, 1):
        content = form(list(reversed(rows)), schedule)
        archive_form(s, t, claim, version, f"分摊表{version}", content)
        doc = quote_events(claim, version, cut, content, events, prices, {"共赔": 13, "定赔": 8})
        reserve(s, t, claim, f"第{version}张合同，报损、抽点和回到原箱的货同时约束四行见证",
                {k: doc[k] for k in ("low", "high", "lower", "upper")}, version=version)


def claim_bulk_scrap_constrains_the_small_recalled_remainder(s):
    t, claim = "索赔/整仓筛留", "留检三件"
    opening(s, t)
    bank_sources(s, t, [(VOUCHER, 40)])
    events = [receipt(1, RAW, 900000, (450000, 450000)),
              mix(2, [row(RAW, 900000)], [row(LOT_A, 1), row(LOT_B, 2),
                                         row(("大仓", "放行"), 899996, (449997, 449997))], 1, (1, 1))]
    origin_slips(s, t, [("集装", events[0]), ("筛出", events[1])])
    cost(s, t, 1, "receive", "留甲", warehouse="E", units=1, minor="40")
    cost(s, t, 2, "receive", "留乙", warehouse="W", units=2, minor="200")
    content = form([shipment("A", LOT_A, "留甲"), shipment("B", LOT_B, "留乙", 2)],
                   [cover(VOUCHER, "B")])
    archive_form(s, t, claim, 1, FIRST, content)
    reserve(s, t, claim, "九十万件中扣除放行货和一件定源报损，留检三件恰有两件涉源",
            {"low": "100", "high": "160",
             "lower": [{"line": "A", "marked": 1}, {"line": "B", "marked": 1}],
             "upper": [{"line": "A", "marked": 0}, {"line": "B", "marked": 2}]})


def claim_competing_vouchers_keep_both_orders(s):
    t, claim = "索赔/顺序分票", "两个固定受损箱"
    opening(s, t)
    bank_sources(s, t, [("活票", 50), ("定票", 30)])
    origin_slips(s, t, [("甲", receipt(1, LOT_A, 1, (1, 1))), ("乙", receipt(1, LOT_B, 1, (1, 1)))])
    cost(s, t, 1, "receive", "甲票", warehouse="E", units=1, minor="40")
    cost(s, t, 2, "receive", "乙票", warehouse="W", units=1, minor="70")
    lines = [shipment("A", LOT_A, "甲票"), shipment("B", LOT_B, "乙票")]
    policies = [
        ([cover("活票", "A", "B"), cover("定票", "A")], 40, 10),
        ([cover("定票", "A"), cover("活票", "A", "B")], 40, 40),
        ([cover("活票", "B", "A"), cover("定票", "A")], 30, 50),
    ]
    for i, (covers, _, _) in enumerate(policies, 1):
        archive_form(s, t, claim, i, f"调单{i}", form(lines, covers))
    for version in (2, 1, 3):
        covers, a, b = policies[version - 1]
        rows = [amount("A", 1, 40, a), amount("B", 1, 70, b)]
        reserve(s, t, claim, f"按第{version}张分票单依次清偿 {covers!r}",
                {"version": version, "low": str(110-a-b), "high": str(110-a-b),
                 "lower": rows, "upper": rows}, version=version)


def claim_purchase_slices_keep_half_even_at_the_original_offset(s):
    t, claim = "索赔/大额边位", "同票三段"
    opening(s, t)
    bank_sources(s, t, closed=False)
    lots = [("E", label) for label in ("首件", "尾前三", "末件")]
    widths = (1, 2, 1)
    origin_slips(s, t, [(f"入仓{i}", receipt(1, lot, n, (n, n)))
                        for i, (lot, n) in enumerate(zip(lots, widths))])
    q, unit = 1000000, 10**18 + 1
    before, after = q * unit + q // 2, q * unit - q // 2
    cost(s, t, 1, "receive", "百万件", warehouse="E", units=q, minor=str(before))
    cost(s, t, 2, "reprice", "折价", receipt="百万件", minor=str(after))
    lines = [shipment(label, lot, "百万件", width, offset)
             for label, lot, width, offset in zip("ABC", lots, widths, (0, q-3, q-1))]
    archive_form(s, t, claim, 1, FIRST, form(lines))
    # The odd integral part makes the first and fourth half-cent round up before repricing and
    # down afterwards. The two adjacent middle positions together continue to cost exactly 2u.
    for seq, edge in ((2, unit-1), (1, unit+1)):
        rows = [amount("A", 1, edge), amount("B", 2, 2*unit), amount("C", 1, edge)]
        reserve(s, t, claim, f"采购成本第{seq}号，首件、原票尾前三及末件按各自累计分位取差",
                {"low": str(2*edge + 2*unit), "high": str(2*edge + 2*unit), "lower": rows},
                cut={"origin": 3, "cost": seq, "bank": 0})


def claim_equal_reserves_print_the_first_codepoint_witness(s):
    t, claim = "索赔/同额见证", "等价箱"
    paired_handover(s, t, claim, with_form=False)
    cost(s, t, 3, "reprice", "乙同价", receipt="采购乙", minor="40")
    # U+E000 precedes U+10000 in the signed form. Both allocations have the same CNY loss.
    first, second = "\ue000", "\U00010000"
    content = form([shipment(second, LOT_A, "采购甲"), shipment(first, LOT_B, "采购乙")])
    archive_form(s, t, claim, 1, FIRST, content)
    rows = [amount(first, 0, 0), amount(second, 1, 40)]
    reserve(s, t, claim, "两个端点各有两份同额见证，按行号码点排序选字典序最小的件数向量",
            {"low": "40", "high": "40", "lower": rows, "upper": rows})


def claim_three_history_cuts_are_independently_selectable(s):
    t, claim = "索赔/三册异时", "不同时点"
    paired_handover(s, t, claim, target="B")
    call(s, t, "origin-record", "补到箱内点数，确认唯一红货在乙", {"known": 4, "replaces": "分箱"},
         book=BOOK, notice="补点", replaces="分箱", event=pair_mix(force_b=True))
    cost(s, t, 3, "reprice", "折价乙", receipt="采购乙", minor="75")
    combinations = [(3, 3, 1), (4, 2, 0), (3, 2, 1), (4, 3, 0),
                    (3, 2, 0), (4, 2, 1), (3, 3, 0), (4, 3, 1)]
    for orig, price, bank in combinations:
        bid = (100 if price == 2 else 75) - (40 if bank else 0)
        possibles = [40, bid] if orig == 3 else [bid]
        cut = {"origin": orig, "cost": price, "bank": bank}
        reserve(s, t, claim, f"独立取收文{orig}、成本{price}、核销{bank}",
                {"cut": cut, "low": str(min(possibles)), "high": str(max(possibles))}, cut=cut)
    reserve(s, t, claim, "不指定三份截止时读取各自最新已知材料",
            {"cut": {"origin": 4, "cost": 3, "bank": 1}, "low": "35", "high": "35"})

    # The amendment selects a different book, work cutoff and bank sheet. The same raw lot
    # was clean in this book. It exists at work 15 and is entirely repacked at work 18.
    other_book, other_sheet = "补册", "未结来款"
    origin_slips(s, t, [("进箱", receipt(10, RAW, 1, (0, 0))),
                         ("换箱", mix(18, [row(RAW, 1)], [row(LOT_B, 1)]))], book=other_book)
    call(s, t, "bank-open", "更正选用尚在第零代的另一张对账单", {"generation": 0},
         statement=other_sheet, packet=PACKET, flow="in", currency="CNY",
         lines=[{"line": "待填", "minor": "1", "refs": []}])
    archive_form(s, t, claim, 2, "换册换表", form([shipment("补查", RAW, "采购甲")], book=other_book,
                                                   statement=other_sheet, through=15))
    reserve(s, t, claim, "更正版采用自己指定的批册、现场流水和银行单",
            {"version": 2, "cut": {"origin": 2, "cost": 3, "bank": 0},
             "low": "0", "high": "0", "upper": [amount("补查", 0, 0)]})
    reserve(s, t, claim, "新表受理后仍能按原版指定的三份材料取最新已知状态",
            {"version": 1, "cut": {"origin": 4, "cost": 3, "bank": 1}, "low": "35", "high": "35"},
            version=1)
    for unknown in (0, 3):
        reserve(s, t, claim, "只重印曾登记的明确版本", {"error": "recall_missing"},
                status=404, version=unknown)


def claim_only_named_applied_faces_are_available(s):
    # This existing, unmodified historical account includes two drafts, ambiguous mandatory
    # references, a manually held partial line and a separate confirmed two-voucher bank line.
    t, claim, book = BANK_TENANT, "银行旧班索赔", "赔件旧收据"
    install_bank_history(s)
    try:
        load_ledger(s, t, book, [("一件", None, receipt(1, LOT_A, 1, (1, 1)))])
        cost(s, t, 1, "receive", "索赔/采购", warehouse="E", units=1, minor="100")
        deposits = [cover(v, "货") for v in ("p2", "p3", "p4", "p5", "p6", "p7", "无此票")]
        line = shipment("货", LOT_A, "索赔/采购")
        archive_form(s, t, claim, 1, FIRST, form([line], deposits, book=book, statement="to-close"))
        call(s, t, "bank-close", "人工暂认及自动配组一起正式核销",
             {"generation": 2, "settlement": {"applied_minor": "9", "suspense_minor": "34"}},
             statement="to-close", decision="索赔/夜班销账", base=1)
        # Close an independent statement against the same frozen FEB packet. Its p4 belongs
        # only to this second statement. frozen-in was reduced again after the source packet.
        bank_rows = [{"line": "另单一", "minor": "4", "refs": ["p4"]},
                     {"line": "另单二", "minor": "14", "refs": ["frozen-in"]}]
        call(s, t, "bank-open", "另单收走同商户的一张候选票及卷上原应收额", {"generation": 0},
             statement="索赔/另单", packet="FEB", flow="in", currency="CNY", lines=bank_rows)
        call(s, t, "bank-close", "另单按原封面值清账", {"settlement": {"applied_minor": "18"}},
             statement="索赔/另单", decision="另单日结", base=0)
        for generation, reclaimed in ((1, 0), (2, 5), (0, 0)):
            cut = {"origin": 1, "cost": 1, "bank": generation}
            reserve(s, t, claim, f"原银行单第{generation}代，只选已销组内p2和人工实销p3",
                    {"lower": [amount("货", 1, 100, reclaimed)], "high": str(100-reclaimed)},
                    version=1, cut=cut)
        archive_form(s, t, claim, 2, "换银行单", form([line], [cover("frozen-in", "货")],
                                                     book=book, statement="索赔/另单"))
        reserve(s, t, claim, "另一银行单使用封卷中冻结的14分，迟到退款已另记营业账",
                {"version": 2, "upper": [amount("货", 1, 100, 14)], "low": "86"})
    finally:
        # The older suite restores this particular archive with foreign keys enabled.
        # Remove only our published import rows so it can restore that same account afterwards.
        with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
            db.execute("DELETE FROM recall_form WHERE tenant=? AND claim=?", (t, claim))
            db.execute("DELETE FROM lot_event WHERE tenant=? AND ticket=?", (t, "索赔/采购"))
            db.execute("DELETE FROM origin_notices WHERE tenant=? AND book=?", (t, book))


def claim_unreconciled_records_can_be_repaired_after_filing(s):
    t, claim = "索赔/证据收齐", "待补单"
    _, cut, expected = paired_handover(s, t, claim)
    # All of these forms pass the registration geometry; evidence is reconciled only on reading.
    cost(s, t, 3, "issue", "已销成本", warehouse="E", order=VOUCHER, units=1, estimate="1")
    cost(s, t, 4, "receive", "同仓两件", warehouse="E", units=2, minor="24")
    for sheet, flow, currency in (("付出", "out", "CNY"), ("外币", "in", "USD")):
        call(s, t, "bank-open", "建方向或币种不同的真实对账单", {"generation": 0, "flow": flow},
             statement=sheet, packet=PACKET, flow=flow, currency=currency,
             lines=[{"line": "来单", "minor": "2", "refs": []}])
    contradicted = [("入", receipt(1, LOT_A, 1, (0, 0))),
                    ("提", mix(2, [row(LOT_A, 1, (1, 1))], [row(LOT_B, 1)]))]
    origin_slips(s, t, contradicted, book="点数矛盾")
    baseline = form([shipment("A", LOT_A, "采购甲")])
    investigations = [
        ("陌生批次", form([shipment("A", ("E", "无货"), "采购甲")])),
        ("采购未到", form([shipment("A", LOT_A, "未到的采购票")])),
        ("仓别错误", form([shipment("A", LOT_A, "采购乙")])),
        ("销货票不能充采购", form([shipment("A", LOT_A, "已销成本")])),
        ("申报件数超余货", form([shipment("A", LOT_A, "同仓两件", 2)])),
        ("票内区段溢出", form([shipment("A", LOT_A, "采购甲", offset=1)])),
        ("查不到索引册", {**baseline, "book": "另一本空册"}),
        ("查不到银行单", {**baseline, "statement": "另张空表"}),
        ("报废点数相互矛盾", {**baseline, "book": "点数矛盾"}),
        ("只收已缴人民币", {**baseline, "statement": "付出"}),
        ("币种不符", {**baseline, "statement": "外币"}),
    ]
    for version, (why, content) in enumerate(investigations, 2):
        archive_form(s, t, claim, version, f"待核{version}", content)
        reserve(s, t, claim, why, {"error": "recall_evidence"}, status=409, version=version)
    reserve(s, t, claim, "原版成本第二张票在成本一号截止尚未到柜", {"error": "recall_evidence"},
            status=409, version=1, cut={**cut, "cost": 1})
    # A form accepted before its purchase ticket arrives becomes readable under the same version.
    cost(s, t, 5, "receive", "未到的采购票", warehouse="E", units=1, minor="17")
    reserve(s, t, claim, "补齐迟到的采购票后可直接复核原来退件的版本",
            {"version": 3, "low": "0", "high": "17"}, version=3)
    for name in ("origin", "cost", "bank"):
        ahead = {"origin": 3, "cost": 5, "bank": 1}
        ahead[name] += 1
        reserve(s, t, claim, f"指定的{name}截止超过本来源头", {"error": "recall_cut"},
                status=409, version=1, cut=ahead)
    reserve(s, t, claim, "逐份退件后旧版原时点仍能出示两个合法金额",
            {"version": 1, "low": expected["low"], "high": expected["high"]}, version=1, cut=cut)


CASES = (claim_compensation_follows_the_designated_box, claim_interior_packing_can_be_the_only_zero_loss,
         claim_repacked_survivors_share_one_physical_witness, claim_bulk_scrap_constrains_the_small_recalled_remainder,
         claim_competing_vouchers_keep_both_orders, claim_purchase_slices_keep_half_even_at_the_original_offset,
         claim_equal_reserves_print_the_first_codepoint_witness, claim_three_history_cuts_are_independently_selectable,
         claim_only_named_applied_faces_are_available, claim_unreconciled_records_can_be_repaired_after_filing)

