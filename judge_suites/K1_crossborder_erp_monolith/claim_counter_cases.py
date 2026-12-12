"""Public behavior where counter imports and the customs archive meet the claim desk."""
from copy import deepcopy
from contextlib import closing
import sqlite3

from claim_fixture import (archive_ack, archive_post, archived_queue, call, cover, form, opening,
                           pair_form, pair_quote, paired_handover, posting, shipment)


def receipt(claim, notice, version=1):
    return {"claim": claim, "notice": notice, "version": version}


def wire_form(content, wire):
    names = {
        "v1": ("batch_book","bank_sheet","work_to","cargo","coverage"),
        "v2": ("book_id","statement_id","through_no","cargo_rows","voucher_rows"),
    }[wire]
    result = dict(zip(names, (content["book"], content["statement"], content["through"], [], [])))
    for row in content["lines"]:
        if wire == "v1":
            line = dict(ref=row["line"], depot=row["lot"][0], batch=row["lot"][1],
                        purchase=row["ticket"], start=row["offset"], qty=row["units"])
        else:
            line = dict(row_id=row["line"], location=row["lot"], purchase_id=row["ticket"],
                        first_piece=row["offset"], piece_count=row["units"])
        result[names[3]].append(line)
    for entry in content["covers"]:
        if wire == "v1":
            result[names[4]].append(dict(payment=entry["voucher"], priority=entry["lines"]))
        else:
            result[names[4]].append(dict(voucher_id=entry["voucher"], line_order=entry["lines"]))
    return result


def claim_old_counters_preserve_textual_coordinates(s):
    t, claim, notice = "文本索赔往来", "0008", "改单九"
    opening(s, t)
    narrow, wide = "9007199254740992", "9007199254740993"
    content = form([shipment("01", ("E|W","甲"), narrow), shipment("1", ("E","W|甲"), wide),
                    shipment("𐀀", ("E","英"), " A "), shipment("\ue000", ("W","英"), "A")],
                   [cover("00017", "1", "𐀀"), cover("17", "\ue000", "01")])
    call(s,t,"recall-file","旧柜交原件",receipt(claim,notice),wire="v1",case_no=claim,change_no=notice,
         prior=0,**wire_form(content,"v1"))
    content["lines"].reverse()
    call(s,t,"recall-file","另一代柜台重送同一合同",receipt(claim,notice),wire="v2",station=1,
         claim_id=claim,form_ref=notice,base_version=97,**wire_form(content,"v2"))
    changed = deepcopy(content)
    for row in changed["lines"]:
        if row["ticket"] == wide:
            row["ticket"] = narrow + " "
    call(s,t,"recall-file","数字相邻和尾空格均有业务含义",{"error":"recall_conflict"},status=409,
         claim=claim,notice=notice,base=0,**changed)


def claim_import_distinguishes_line_order_from_cover_priority(s):
    t, claim = "保单次序移交", "乙柜"
    opening(s,t)
    content = form([shipment("a",("E","1"),"甲"),shipment("b",("W","2"),"乙")],
                   [cover("Z","b","a"),cover("A","a")])
    first = {"case_no":claim,"change_no":"递交","prior":0,**wire_form(content,"v1")}
    call(s,t,"recall-file","一次提交的两种表头内容相同",receipt(claim,"递交"),wire="v1",station=1,
         lines=list(reversed(content["lines"])),covers=content["covers"],**first)
    for index in (0,1):
        changed = deepcopy(content)
        if index == 0:
            changed["covers"].reverse()
        else:
            changed["covers"][0]["lines"].reverse()
        call(s,t,"recall-file","改变合同票据优先级",{"error":"recall_conflict"},status=409,
             claim=claim,notice="递交",base=0,**changed)
    imported = wire_form(content,"v2")
    imported["cargo_rows"][0]["lot"] = ["E","邻仓"]
    call(s,t,"recall-file","同张 v2 单内两套批号相撞",{"error":"invalid_request"},
         status=400,wire="v2",claim_id=claim,form_ref="下一件",base_version=1,**imported)
    call(s,t,"recall-file","纠正表头后原收件号可用",receipt(claim,"下一件",2),wire="v2",
         claim_id=claim,form_ref="下一件",base_version=1,**wire_form(content,"v2"))


def claim_live_reserve_refreshes_across_counters_without_a_sale(s):
    t, claim = "两柜共用实时报价", "卷一"
    _, cut, initial = paired_handover(s,t,claim)
    call(s,t,"report","首柜看当前报价",initial,report="recall_reserve",claim=claim)
    call(s,t,"recall-file","隔壁柜改赔付对象",receipt(claim,"移至乙",2),station=1,
         claim=claim,notice="移至乙",base=1,**pair_form("B"))
    call(s,t,"report","同一营业修订再读应看见新保单",pair_quote(claim,"B",2),
         report="recall_reserve",claim=claim)
    call(s,t,"report","旧柜按原表号和三个独立截止重读",initial,wire="v2",
         claim_id=claim,form_version=1,source_cut=dict(origin_seq=cut["origin"],cost_seq=cut["cost"],
                                                      bank_gen=cut["bank"]),report="recall_reserve")


def claim_pending_receipts_refresh_across_counters_at_the_same_trade_revision(s):
    t, claim = "理赔与营业分账", "卷一"
    first, second, _ = archived_queue(s,t,claim)
    delivery = "第一次回执"
    archive_post(s,t,posting(first,delivery))
    call(s,t,"report","初次查询未签收凭证",{"balance":"100","pending":["初封","核减","复核零差"]},
         report="recall_postings",claim=claim)
    call(s,t,"recall-ack","另一柜签收历史过账",posting(first,delivery),station=1,claim=claim,
         edition=first["edition"],delivery=delivery)
    call(s,t,"report","保留余额并移出已签收原件",{"balance":"100","posted":["初封"],"pending":["核减","复核零差"]},
         report="recall_postings",claim=claim)
    call(s,t,"recall-apply","继续入负差额",posting(second,"下份"),station=1,claim=claim,
         edition=second["edition"],delivery="下份")
    call(s,t,"report","另一柜入负差额后刷新待签收清单",{"balance":"60","posted":["初封","核减"],
         "pending":["核减","复核零差"]},report="recall_postings",claim=claim)


def page(doc, posted=False, acknowledged=False):
    return {k:doc[k] for k in ("claim","edition","high","delta")} | {
        "posted":posted, "acknowledged":acknowledged}


def slip(doc):
    return {k:doc[k] for k in ("claim","edition")}


def claim_packet_freezes_all_editions_at_draft(s):
    t, claim, packet = "口岸双回执归档", "卷一", "关箱页"
    first, second, _ = archived_queue(s,t,claim)
    archive_post(s,t,posting(first,"原过账"))
    draft = call(s,t,"clearance-draft","旧柜装入同一案两份原件",{"state":"review"},wire="v1",
                 envelope=packet,cutoff=1,recall_slips=[slip(second),slip(first)])
    archive_ack(s,t,first)
    archive_post(s,t,posting(second,"次过账"))
    call(s,t,"clearance-seal","签封已经装好附页的口岸卷",{"state":"sealed"},wire="v2",station=1,
         packet_id=packet,book_revision=1,checksum=draft["digest"])
    s.restart(1)
    expected = {"packet":packet,"revision":1,"pages":[page(first,True),page(second)]}
    call(s,t,"clearance-evidence","重印制单时的两个签收状态",expected,station=1,packet=packet,attachment="recall")
    call(s,t,"clearance-draft","两张单调换装订次序仍可认原卷",{"state":"sealed"},station=1,
         packet=packet,revision=1,recall_slips=[slip(first),slip(second)])


def claim_bad_appendix_rolls_back_the_entire_customs_packet(s):
    t, claim, packet = "柜台装订退件", "卷一", "重办关箱"
    first, second, _ = archived_queue(s,t,claim)
    missing = {"claim":claim,"edition":"未归档"}
    call(s,t,"clearance-draft","第二份原件不存在",{"error":"recall_missing"},status=404,
         packet=packet,revision=1,recall_slips=[slip(first),missing])
    call(s,t,"clearance-view","拒绝装订后查原卷号",{"error":"unknown_packet"},status=404,packet=packet)
    call(s,t,"clearance-draft","同号补齐材料再次制单",{"state":"review"},station=1,packet=packet,
         revision=1,recall_slips=[slip(first)])
    call(s,t,"clearance-draft","同修订换掉已归档的原件",{"error":"packet_conflict"},status=409,
         packet=packet,revision=1,recall_slips=[slip(second)])
    call(s,t,"clearance-audit","失败申请和替换都不应占一条审计",{
        "events":[{"phase":"draft","station":"office","revision":1}]},packet=packet)
    call(s,t,"clearance-evidence","仍可重印原附件",{"pages":[page(first)]},packet=packet,attachment="recall")


def claim_older_packet_indexes_cannot_reconstruct_missing_paper(s):
    t, claim = "交班残卷", "卷一"
    first, _, _ = archived_queue(s,t,claim)
    for packet in ("附件遗失","当年无附件"):
        call(s,t,"clearance-draft","交班已有报关卷",{"state":"review"},packet=packet,revision=1)
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("INSERT INTO clearance_claim_pages(tenant,packet,claim,edition) VALUES(?,?,?,?)",
                   (t,"附件遗失",claim,first["edition"]))
    call(s,t,"clearance-evidence","仍可正常重印营业凭证",{"packet":"附件遗失","revision":1},packet="附件遗失")
    call(s,t,"clearance-evidence","有目录却没原件要告知查档人",{"error":"recall_archive_missing"},
         status=409,packet="附件遗失",attachment="recall")
    call(s,t,"clearance-evidence","从未附过追偿单的旧卷有空附页",{"pages":[]},packet="当年无附件",attachment="recall")
    call(s,t,"clearance-evidence","同柜可换回普通证据通道",{"packet":"当年无附件","revision":1,"next":None},
         packet="当年无附件")


CASES = (claim_old_counters_preserve_textual_coordinates, claim_import_distinguishes_line_order_from_cover_priority,
         claim_live_reserve_refreshes_across_counters_without_a_sale, claim_pending_receipts_refresh_across_counters_at_the_same_trade_revision,
         claim_packet_freezes_all_editions_at_draft, claim_bad_appendix_rolls_back_the_entire_customs_packet,
         claim_older_packet_indexes_cannot_reconstruct_missing_paper)
