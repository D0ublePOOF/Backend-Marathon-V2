"""Archived originals for customs counters receiving joint insurance files."""
from contextlib import closing
from copy import deepcopy
import json
import sqlite3

from claim_fixture import archive_form, call, pair_form, pair_quote, paired_handover


def deposit(until=90):
    return {"kind":"credit","amount":"70","until":until}


def settlement(amount):
    return {"kind":"charge","amount":str(amount)}


def put_paper(db,t,fund,seq,notice,day,entry,replaces=None):
    db.execute("INSERT INTO fund_paper(tenant,fund,seq,notice,day,replaces,entry) VALUES(?,?,?,?,?,?,?)",
               (t,fund,seq,notice,day,replaces,json.dumps(entry,ensure_ascii=False)))


def charge(face, returned=0):
    left = face - returned
    allocated = min(70, left)
    return {"charge":"首扣","face":str(face),"returned":str(returned),"uncovered":str(left-allocated),
            "allocations":[{"credit":"保障额","amount":str(allocated)}] if allocated else []}


def put_seal(db,t,fund,edition,previous,posting,day,version,known,display):
    claim, file = "当事案", "联保卷"
    quoted = pair_quote(claim,"A" if version==1 else "B",version)
    quote = {n:quoted[n] for n in ("cut","low","high")}
    for side in ("lower","upper"):
        quote[side] = [{"claim":claim,**r} for r in quoted[side]]
    members = [{"claim":claim,"version":version,"weight":1}]
    request = dict(fund=fund,file=file,edition=edition,previous=previous,posting=posting,
                   day=day,members=members,cut=quote["cut"])
    document = dict(fund=fund,file=file,edition=edition,previous=previous,posting=posting,
                    known=known,day=day,quote=quote,charge=display)
    db.execute("INSERT INTO pool_archive(tenant,fund,file,edition,ordinal,posting,root_notice,request,receipt) "
               "VALUES(?,?,?,?,?,?,?,?,?)", (t,fund,file,edition,version,posting,"首扣",
               json.dumps(request,ensure_ascii=False),json.dumps(document,ensure_ascii=False)))


def fund_history(db,t,fund,corrected=True):
    put_paper(db,t,fund,1,"保障额",1,deposit())
    put_paper(db,t,fund,2,"首扣",3,settlement(100))
    put_seal(db,t,fund,"甲版",None,"首扣",3,1,2,charge(100))
    if corrected:
        put_paper(db,t,fund,3,"核减",8,settlement(60),"首扣")
        put_seal(db,t,fund,"乙版","甲版","核减",8,2,3,charge(60))
        put_paper(db,t,fund,4,"退回",9,{"kind":"return","charge":"首扣","amount":"25"})


def handed_over(s,t,funds):
    c = "当事案"
    paired_handover(s,t,c)
    archive_form(s,t,c,2,"换箱",pair_form("B"))
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        for name,corrected in funds:
            fund_history(db,t,name,corrected)


def ref(fund,edition,through):
    return {"fund":fund,"file":"联保卷","edition":edition,"through":through}


def expected(slip,issued,known,debited):
    return {**slip,"issued":str(issued),"known":known,"charge":debited}


def joint_customs_original_and_revised_funding_have_different_dates(s):
    t, f, packet = "口岸/两份账", "联保金", "清关原件"
    handed_over(s,t,[(f,True)])
    older, newer = ref(f,"甲版",4), ref(f,"乙版",9)
    call(s,t,"clearance-draft","四日与九日核账两页一同收件",{"state":"review"},
         packet=packet,revision=1,pool_slips=[older,newer])
    # Sorted by the document keys according to Unicode, 乙 precedes 甲.
    pages = [expected(newer,60,4,charge(60,25)),expected(older,100,4,None)]
    call(s,t,"clearance-evidence","旧原件仍写100而四日的已知扣款已移走",{"pages":pages},
         station=1,packet=packet,attachment="fund")
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        put_paper(db,t,f,5,"再退",9,{"kind":"return","charge":"首扣","amount":"5"})
    s.restart(0)
    call(s,t,"clearance-evidence","新退款后重启重印原先归档的两页",{"packet":packet,"revision":1,"pages":pages},
         packet=packet,attachment="fund",exact=True)


def joint_customs_honors_two_fund_heads_in_a_single_packet(s):
    t, f1, f2, packet = "口岸/共号", "G#01", "G#1", "同号卷"
    handed_over(s,t,[(f1,True),(f2,False)])
    first,second=ref(f1,"甲版",9),ref(f2,"甲版",9)
    call(s,t,"clearance-draft","三代柜台装订同号不同基金原卷",{"state":"review"},wire="v1",
         envelope=packet,cutoff=1,pool_slips=[second,first])
    pages=[expected(first,100,4,charge(60,25)),expected(second,100,2,charge(100))]
    call(s,t,"clearance-evidence","每本基金的收文头和根扣款各取各的",{"pages":pages},wire="v2",
         packet_id=packet,attachment="fund")
    call(s,t,"clearance-draft","跨柜重放乱序附件",{"state":"review"},wire="v2",
         packet_id=packet,book_revision=1,pool_slips=[first,second])
    moved=deepcopy(first)
    moved["through"]=8
    call(s,t,"clearance-draft","更改原单核账日属于换件",{"error":"packet_conflict"},status=409,
         packet=packet,revision=1,pool_slips=[second,moved])


def joint_customs_incomplete_mixed_bundle_can_be_filed_again(s):
    t, f, packet = "口岸/联合补档", "G", "重新装卷"
    handed_over(s,t,[(f,False)])
    real=ref(f,"甲版",2)
    bad=ref(f,"尚未签发",9)
    call(s,t,"clearance-draft","混合单据的第二张没有原件",{"error":"pool_missing"},status=404,
         packet=packet,revision=1,pool_slips=[real,bad])
    call(s,t,"clearance-audit","整卷退回后查不到原审计号",{"error":"unknown_packet"},status=404,packet=packet)
    call(s,t,"clearance-draft","原号重办",{"state":"review"},station=1,packet=packet,revision=1,pool_slips=[real])
    call(s,t,"clearance-evidence","早于扣款日的附页仍须印签发的高值",{"pages":[expected(real,100,2,None)]},
         packet=packet,attachment="fund")
    call(s,t,"clearance-evidence","营业证据仍可独立查",{"packet":packet,"revision":1,"next":None},packet=packet)


def joint_customs_directory_distinguishes_a_lost_page_from_no_attachment(s):
    t, f = "口岸/附件交班", "G"
    handed_over(s,t,[(f,False)])
    for packet in ("缺印件","无原件目录"):
        call(s,t,"clearance-draft","旧批次交接",{"state":"review"},packet=packet,revision=1)
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("INSERT INTO clearance_pool_slip(tenant,packet,fund,file,edition,as_of_day) "
                   "VALUES(?,?,?,?,?,?)",(t,"缺印件",f,"联保卷","甲版",7))
    call(s,t,"clearance-evidence","目录还在而复印件缺页",{"error":"pool_archive_missing"},status=409,
         packet="缺印件",attachment="fund")
    call(s,t,"clearance-evidence","当年没有联保附件",{"pages":[]},packet="无原件目录",attachment="fund")


CASES = (joint_customs_original_and_revised_funding_have_different_dates,
         joint_customs_honors_two_fund_heads_in_a_single_packet,
         joint_customs_incomplete_mixed_bundle_can_be_filed_again,
         joint_customs_directory_distinguishes_a_lost_page_from_no_attachment)
