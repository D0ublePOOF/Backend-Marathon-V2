"""Counter handover, accepted notices, immutable editions and reserve payments."""
from copy import deepcopy

from claim_fixture import (
    FIRST, LOT_A, LOT_B, VOUCHER, amount, archive_ack, archive_form, archive_post, archive_seal,
    archived_queue, call, cost, cover, differ, fields, form, observe, opening, pair_form,
    pair_quote, paired_handover, posting, quotation, sealed, shipment,
)


def file_form(s, t, claim, notice, base, content, stage, *, status=200, error=None, version=None, station=0):
    want = {"error": error} if error else {"claim": claim, "notice": notice, "version": version}
    return call(s, t, "recall-file", stage, want, station=station, status=status, exact=True,
                claim=claim, notice=notice, base=base, **content)


def editions(s, t, claim, stage, expected, **opts):
    return call(s, t, "report", stage, expected, report="recall_postings", claim=claim, **opts)


def delivery(s, t, action, doc, key, stage, expected, *, station=0, status=200):
    return call(s, t, action, stage, expected, station=station, status=status, exact=True,
                claim=doc["claim"], edition=doc["edition"], delivery=key)


def claim_filing_checks_shared_purchase_intervals_before_acceptance(s):
    t, claim, notice = "索赔/收文区段", "尚待到柜", "待验-0007"
    opening(s, t)
    # These lots have distinct tuple identities, identical delimiter-joined text, and adjacent
    # positions on one order. The same offset on another ticket is independently available.
    arr = [shipment("A", ("仓|区", "007"), "同票", 2, 0),
           shipment("B", ("仓", "区|007"), "同票", 2, 2),
           shipment("C", ("仓", "区|7"), "另一票", 1, 0)]
    content = form(arr, [cover("未兑现", "B", "A")])
    errors = []
    for why, name, value in (("同票段相交", "offset", 1), ("布尔偏移", "offset", True),
                             ("超过安全序数", "offset", 2**53), ("同一实物批重复", "lot", arr[0]["lot"]),
                             ("重复行号", "line", "A"), ("过量不可装箱", "units", 12)):
        bad = deepcopy(content)
        bad["lines"][1][name] = value
        errors.append((why, bad))
    for why, instructions in (("票内两次点同一行", [cover("票", "A", "A")]),
                              ("点到单外行", [cover("票", "账外")]),
                              ("两次使用同一赔款号", [cover("票", "A"), cover("票", "C")])):
        errors.append((why, {**content, "covers": instructions}))
    for why, bad in errors:
        file_form(s, t, claim, notice, 0, bad, why, status=422, error="invalid_recall")
    file_form(s, t, claim, notice, 0, content, "修正后仍用原单号，成本和银行凭据都可稍后到",
              version=1, station=1)
    changed = dict(content, through=content["through"] + 1)
    file_form(s, t, claim, "下一单", 0, changed, "更正不能跳过已登记基础版", status=409, error="recall_stale")
    file_form(s, t, claim, "下一单", 1, changed, "同一退单号用正确前版重提", version=2)


def claim_notice_reprint_uses_signed_order_and_ignores_later_base(s):
    t, claim = "索赔/收文原意", "合同组"
    opening(s, t)
    initial = form([shipment("B", LOT_B, "采购乙"), shipment("A", LOT_A, "采购甲")],
                   [cover("先赔", "B", "A"), cover("再赔", "A", "B")])
    archive_form(s, t, claim, 1, FIRST, initial)
    archive_form(s, t, claim, 2, "已受理修正", {**initial, "through": 50})
    canonical = dict(initial, lines=initial["lines"][::-1])
    file_form(s, t, claim, FIRST, 72, canonical, "旧版复送，行清单换序及新base不改原收文", version=1)
    variants = [
        ("整张赔款单序调换", {**canonical, "covers": canonical["covers"][::-1]}),
        ("一票内赔款对象顺序调换",
         {**canonical, "covers": [cover("先赔", "A", "B"), cover("再赔", "A", "B")]}),
        ("同号改现场时点", {**canonical, "through": 29}),
    ]
    for why, changed in variants:
        file_form(s, t, claim, FIRST, 99, changed, why, status=409, error="recall_conflict")
    file_form(s, t, claim, "下一单", 2, canonical, "同号异内容退件不推进该案登记版", version=3, station=1)


def claim_competing_revisions_commit_one_predecessor(s):
    t, claim = "索赔/同时改书", "底版一次"
    paired_handover(s, t, claim)
    instructions = [("改甲", pair_form("A")), ("改乙", pair_form("B"))]
    calls = [("recall-file", {"tenant": t, "claim": claim, "base": 1, "notice": name, **content}, "v3", i)
             for i, (name, content) in enumerate(instructions)]
    replies = s.simultaneous(calls)
    codes = sorted(code for code, _ in replies)
    fields("recall-file", "两柜均持第一版，独立更改同一案卷", (), codes, [200, 409])
    winner = next(i for i, (code, _) in enumerate(replies) if code == 200)
    loser = 1 - winner
    for i, (name, _) in enumerate(instructions):
        wanted = {"claim": claim, "notice": name, "version": 2} if i == winner else {"error": "recall_stale"}
        observe("recall-file", "同一基础版只受理一张，败方没有预留下一号", replies[i], wanted,
                status=200 if i == winner else 409, exact=True)
    name, content = instructions[loser]
    file_form(s, t, claim, name, 2, content, "另一柜补看现版后可重用原退件号", version=3, station=winner)


def claim_failed_seals_leave_the_edition_and_serial_reusable(s):
    t, claim = "索赔/封卷拒收", "补票再封"
    _, old_cut, original = paired_handover(s, t, claim)
    first = sealed(original, "首封")
    archive_seal(s, t, first)
    # The accepted amendment still lacks an external purchase voucher.
    amended = pair_form()
    amended["lines"][0]["ticket"] = "补到乙票"
    archive_form(s, t, claim, 2, "换采购凭证", amended)
    edition = "待发再封"
    stale = [(1, old_cut), (2, {**old_cut, "origin": 2}),
             (2, {**old_cut, "cost": 1}), (2, {**old_cut, "bank": 0})]
    for version, cut in stale:
        call(s, t, "recall-seal", "旧登记或任一旧来源时点均不得占用本次封号",
             {"error": "recall_stale"}, status=409, claim=claim, edition=edition, version=version, cut=cut)
    call(s, t, "recall-seal", "现有头寸仍缺乙票，当前封号退回", {"error": "recall_evidence"}, status=409,
         claim=claim, edition=edition, version=2, cut=old_cut)
    call(s, t, "recall-copy", "失败封件在另一柜没有草档", {"error": "recall_missing"}, status=404,
         claim=claim, edition=edition, station=1)
    cost(s, t, 3, "receive", "补到乙票", warehouse="W", units=1, minor="70")
    new_cut = {**old_cut, "cost": 3}
    lower = [amount("A", 1, 40, 40), amount("B", 0, 0)]
    upper = [amount("A", 0, 0), amount("B", 1, 70)]
    document = sealed(quotation(claim, 2, new_cut, lower, upper), edition, 2, "首封", 100)
    call(s, t, "recall-seal", "补齐凭证，同一号应紧接首封并冲减30分", document, exact=True, station=1,
         claim=claim, edition=edition, version=2, cut=new_cut)


def claim_archived_editions_reprint_after_business_moves(s):
    t, claim = "索赔/封后补料", "不可改印"
    first, second, _ = archived_queue(s, t, claim)
    # Repricing changes both current witnesses, after three editions have already been sealed.
    cost(s, t, 3, "reprice", "尾市打折", receipt="采购乙", minor="20")
    s.restart(1)
    for doc in (second, first):
        call(s, t, "recall-copy", "据原封存回执重印历史见证、差额和三个截止", doc, exact=True, station=1,
             claim=claim, edition=doc["edition"])
    call(s, t, "recall-seal", "旧版和旧截止同时重送，须取回第一次封卷", first, exact=True,
         claim=claim, edition=first["edition"], version=1, cut=first["cut"])
    for version, cut in ((2, first["cut"]), (1, {**first["cut"], "bank": 0})):
        call(s, t, "recall-seal", "同号改版或改一份截止，原封卷仍在", {"error": "recall_conflict"},
             status=409, claim=claim, edition=first["edition"], version=version, cut=cut)
    call(s, t, "recall-copy", "冲突退件后从另一柜重印首次投递差额",
         {"delta": "100", "high": "100", "serial": 1}, claim=claim, edition=first["edition"])


def claim_posting_serials_book_positive_negative_and_zero_deltas(s):
    t, claim = "索赔/顺序入金", "三版交付"
    docs = archived_queue(s, t, claim)
    deliveries = ("实收一", "实收二", "实收零")
    delivery(s, t, "recall-apply", docs[1], deliveries[1], "先投第二版，头版尚未入账",
             {"error": "recall_predecessor"}, status=409)
    for i, (doc, key) in enumerate(zip(docs, deliveries)):
        delivery(s, t, "recall-apply", doc, key, "前一版一经过账即放行下一版，差额可正、负或零",
                 posting(doc, key), station=i % 2)
    editions(s, t, claim, "三笔资金均已记账，签收岗位尚未领取任何一版",
             {"balance": "60", "posted": [d["edition"] for d in docs], "pending": [d["edition"] for d in docs]})


def claim_signatures_track_the_original_delivery_separately(s):
    t, claim = "索赔/签收独立", "已汇未签"
    one, two, three = archived_queue(s, t, claim)
    paid1, paid2 = posting(one, "资金一"), posting(two, "资金二")
    archive_post(s, t, paid1)
    archive_post(s, t, paid2, still_unsigned=(one["edition"], two["edition"]))
    names = [d["edition"] for d in (one, two, three)]
    editions(s, t, claim, "两版过账三版尚待签收", {"balance": "60", "posted": names[:2], "pending": names})
    delivery(s, t, "recall-ack", one, "资金二", "已过账但签的是别版投递号",
             {"error": "recall_ack"}, status=409)
    delivery(s, t, "recall-ack", three, "资金三", "尚未过账的一版不能先签收",
             {"error": "recall_ack"}, status=409)
    delivery(s, t, "recall-ack", two, "资金二", "第二版先于第一版签收，返回原过账凭据", paid2, station=1)
    delivery(s, t, "recall-ack", two, "资金二", "换柜重签同一回单", paid2)
    editions(s, t, claim, "签收只移除已签的第二版，保留待签首版及待汇第三版",
             {"claim": claim, "balance": "60", "posted": names[:2], "pending": [names[0], names[2]]})
    delivery(s, t, "recall-ack", one, "资金一", "补签首张返回原来100分余额", paid1, station=1)


def claim_restart_between_payment_and_signature_reuses_first_receipt(s):
    t, claim = "索赔/汇出断点", "交班"
    one, two, three = archived_queue(s, t, claim)
    archive_post(s, t, posting(one, "旧汇"))
    archive_ack(s, t, one)
    first_payment = posting(two, "真实汇号")
    delivery(s, t, "recall-apply", two, "真实汇号", "交班前负40分汇出成功", first_payment, station=1)
    s.restart(1)
    # The first delivery reply has been lost by the interrupted clerk, with no signature yet.
    for key, station in (("重发未用号", 0), ("真实汇号", 1)):
        delivery(s, t, "recall-apply", two, key, "重启并换柜重送，重印首次过账号及当时的余额",
                 first_payment, station=station)
    delivery(s, t, "recall-ack", two, "重发未用号", "重送号不能代替首次实际投递签收",
             {"error": "recall_ack"}, status=409)
    delivery(s, t, "recall-apply", three, "重发未用号", "重送的空号还能投第三版，第二版尚未签",
             posting(three, "重发未用号"))
    delivery(s, t, "recall-apply", two, "重发未用号", "第三版实际用号后，再拿该号重送第二版须拒收",
             {"error": "recall_delivery"}, status=409)
    delivery(s, t, "recall-ack", two, "真实汇号", "原投递的回执在中断后仍能签收", first_payment)
    editions(s, t, claim, "重发没有再扣40分，只剩第三版未签", {"balance": "60", "pending": [three["edition"]]})


def claim_merchants_partition_delivery_races_across_claims(s):
    t = "索赔/两案争一号"
    _, _, first_quote = paired_handover(s, t, "案甲")
    archive_form(s, t, "案乙", 1, FIRST, pair_form("B"))
    docs = [sealed(first_quote, "同一版名"), sealed(pair_quote("案乙", "B"), "同一版名")]
    for doc in docs:
        archive_seal(s, t, doc)
    key = "跨案汇号-001"
    plans = [("recall-apply", {"tenant": t, "claim": doc["claim"], "edition": doc["edition"],
                               "delivery": key}, "v3", i) for i, doc in enumerate(docs)]
    results = s.simultaneous(plans)
    fields("recall-apply", "同商户两案同时争首次汇号", (), sorted(code for code, _ in results), [200, 409])
    winner = next(i for i, (code, _) in enumerate(results) if code == 200)
    for i, doc in enumerate(docs):
        want = posting(doc, key) if i == winner else {"error": "recall_delivery"}
        observe("recall-apply", "跨案投递竞争只准一次产生资金回执", results[i], want, 200 if i == winner else 409)
    losing = docs[1-winner]
    editions(s, t, losing["claim"], "争号失败一案仍保留未付款、待签的原卷",
             {"posted": [], "pending": [losing["edition"]], "balance": "0"})
    delivery(s, t, "recall-apply", losing, "下一批", "败方案改号即可首次入账", posting(losing, "下一批"))
    call(s, t, "recall-apply", "陌生封卷先报告缺号", {"error": "recall_missing"}, status=404,
         claim=losing["claim"], edition="未出具", delivery=key)
    other = "索赔/另一商户的同号"
    _, _, other_quote = paired_handover(s, other, docs[winner]["claim"])
    separate = sealed(other_quote, "同一版名")
    archive_seal(s, other, separate)
    delivery(s, other, "recall-apply", separate, key, "另一商户可独立使用相同案名封号及汇号",
             posting(separate, key), station=1)


def claim_end_to_end_handover_keeps_the_trading_ledger_intact(s):
    t, claim = "索赔/柜台全程", "正常索赔单"
    content, cut, quote = paired_handover(s, t, claim, target="B", with_form=False)
    file_form(s, t, claim, FIRST, 0, content, "正常登记", version=1)
    call(s, t, "report", "实际申报与已核销银行面值共同出价", quote, exact=True, station=1,
         report="recall_reserve", claim=claim)
    doc = sealed(quote, "承保封卷")
    call(s, t, "recall-seal", "柜台按当前三册时点正式封卷", doc, exact=True,
         claim=claim, edition=doc["edition"], version=1, cut=cut)
    call(s, t, "recall-copy", "取新封成的完整纸本", doc, exact=True, station=1,
         claim=claim, edition=doc["edition"])
    paid = posting(doc, "银票001")
    delivery(s, t, "recall-apply", doc, "银票001", "出纳首次记准备金", paid)
    delivery(s, t, "recall-ack", doc, "银票001", "收件人签章还单", paid, station=1)
    editions(s, t, claim, "交接完成，账上只列已过账一笔", {"claim": claim, "balance": "60",
            "posted": [doc["edition"]], "pending": []}, exact=True)
    call(s, t, "snapshot", "索赔登记、核算、封卷、过账及签收均独立于营业账",
         {"revision": 1, "posting_count": 1, "net": "40", "stock": {"E": 19, "W": 20}})


CASES = (claim_filing_checks_shared_purchase_intervals_before_acceptance,
         claim_notice_reprint_uses_signed_order_and_ignores_later_base,
         claim_competing_revisions_commit_one_predecessor, claim_failed_seals_leave_the_edition_and_serial_reusable,
         claim_archived_editions_reprint_after_business_moves, claim_posting_serials_book_positive_negative_and_zero_deltas,
         claim_signatures_track_the_original_delivery_separately,
         claim_restart_between_payment_and_signature_reuses_first_receipt,
         claim_merchants_partition_delivery_races_across_claims, claim_end_to_end_handover_keeps_the_trading_ledger_intact)

