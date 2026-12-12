"""Cross-claim cover notes at the public counter, with independently admissible handovers."""
from itertools import product

from claim_fixture import (
    BOOK, CLEAR, FIRST, LOT_A, LOT_B, RAW, STATEMENT, VOUCHER, archive_form, bank_sources, call,
    cost, cover, form, opening, origin_slips, pair_mix, paired_handover, shipment,
)
from joint_quote_oracle import expected_quote
from origin_quality_cases import U, X, Y, Z, mix, nested_events, receipt, row


def member(claim, weight=1, version=1):
    return {"claim":claim, "weight":weight, "version":version}


def ledger(s, tenant, events, receipts, paid):
    warehouses = sorted({"E", "W", *(v[0] for v in receipts.values())})
    opening(s, tenant, warehouses)
    generation = bank_sources(s, tenant, list(paid.items()), closed=bool(paid))
    for seq, (ticket, (warehouse, units, total)) in enumerate(receipts.items(), 1):
        cost(s, tenant, seq, "receive", ticket, warehouse=warehouse, units=units, minor=str(total))
    origin_slips(s, tenant, [(f"班单{i}", event) for i, event in enumerate(events, 1)])
    return {"origin":len(events), "cost":len(receipts), "bank":generation}


def retain(s, tenant, sheets):
    for name, content in sheets.items():
        archive_form(s, tenant, name, 1, FIRST, content)


def quote(s, tenant, members, cut, expected, stage, *, status=200, station=0, wire="v3"):
    return call(s, tenant, "pool-quote", stage, expected, status=status, station=station, wire=wire,
                exact=True, members=members, cut=cut)


def pool_cross_filed_goods_have_one_real_purchase_interval(s):
    t = "合卷/三方货券"
    x, y = ("E","复用|007"), ("E","复用|7")
    events = [receipt(2,x,2,(0,0)), receipt(3,y,1,(0,0))]
    prices = {"原收":("E",6,23), "副收":("E",6,23)}
    cut = ledger(s,t,events,prices,{})
    a = form([shipment("入库",x,"原收",2,1)])
    b = form([shipment("入库",x,"原收",2,1), shipment("尾段",y,"原收",1,3)])
    retain(s,t,{"左案":a,"右案":b})
    members = [member("右案",5), member("左案",8)]
    straight = expected_quote(members,{"左案":a,"右案":b},cut,prices,{},events=events)
    quote(s,t,members,cut,straight,"共有货位和同一采购票相邻的一箱可一起登记",station=1)
    origin_slips(s,t,[("替代东仓",events[0]),("替代尾段",events[1])],book="别册")
    call(s,t,"bank-open","从同一旧营业卷另开银行底稿",{"generation":0},statement="别张银行单",
         packet="营业底卷",flow="in",currency="CNY",lines=[{"line":"未结","minor":"1","refs":[]}])
    other_ticket = form([shipment("单独有效",x,"副收",2,1)])
    shifted_copy = form([shipment("单独有效",x,"原收",2,2)])
    overlap = form([shipment("单独有效",y,"原收",1,2)])
    for revision, other in enumerate((other_ticket, shifted_copy, overlap,
                                     {**b,"through":31}, {**b,"book":"别册"}, {**b,"statement":"别张银行单"}), 2):
        archive_form(s,t,"右案",revision,f"更正{revision}",other)
        changed = [member("左案"),member("右案",5,revision)]
        quote(s,t,changed,cut,{"error":"pool_mismatch"},"两份各自受理过的原表不能合用",status=409)
    quote(s,t,members,cut,straight,"退件后仍可按原版结算",wire="v2")
    quote(s,t,[member("左案",True)],cut,{"error":"pool_invalid"},"布尔值未填写合同份额",status=422)
    quote(s,t,[member("左案"),member("左案",2)],cut,{"error":"pool_invalid"},"同一案号不能坐两个席位",status=422)
    quote(s,t,[member("左案",1,9)],cut,{"error":"recall_missing"},"请求未曾受理的明确版本",status=404)


def pool_one_physical_cent_is_divided_once_at_its_ticket_position(s):
    t = "合卷/精确持份"
    x, y = ("E","同票头"), ("E","同票末")
    events = [receipt(1,x,1,(1,1)),receipt(1,y,2,(2,2))]
    q, unit = 1_000_000, 10**18 + 1
    before, after = q*unit+q//2, q*unit-q//2
    prices = {"同票":("E",q,before)}
    cut = ledger(s,t,events,prices,{})
    a, b, c = "\ue000", "\U00010000", "储运"
    sheets = {
        a: form([shipment("分包",y,"同票",2,q-2),shipment("仓单",x,"同票",1,0)]),
        b: form([shipment("仓单",x,"同票",1,0)]),
        c: form([shipment("仓单",x,"同票",1,0),shipment("分包",y,"同票",2,q-2)]),
    }
    retain(s,t,sheets)
    cost(s,t,2,"reprice","尾差复核",receipt="同票",minor=str(after))
    for weights, seq, total in [((1,1,1),2,after),((999983,999979,499979),1,before),
                                ((1_000_000,1_000_000,1_000_000),2,after)]:
        members = [member(name,weight) for name,weight in zip((b,a,c),weights)]
        when = {**cut,"cost":seq}
        expected = expected_quote(members,sheets,when,{"同票":("E",q,total)},{},events=events)
        quote(s,t,members,when,expected,"先核这一箱的原票货位，再分各家应领的整分",station=1)


def pool_shared_vouchers_follow_the_endorsement_chain(s):
    t = "合卷/相互背书"
    x, y, z = ("E","内仓"), ("W","西一"), ("W","西二")
    events = [receipt(1,lot,1,(1,1)) for lot in (x,y,z)]
    receipts = {"甲购":("E",1,40),"乙购":("W",1,41),"丙购":("W",1,27)}
    paid = {"共票":55,"定票":40,"小票":15}
    cut = ledger(s,t,events,receipts,paid)
    a,b = "乙货主","甲货主"
    one = form([shipment("00",x,"甲购")],[cover("共票","00"),cover("定票","00")])
    two = form([shipment("00",y,"乙购"),shipment("另仓",z,"丙购")],
               [cover("小票","另仓"),cover("共票","另仓","00")])
    revised = {**two, "covers":[cover("共票","00","另仓"),cover("小票","另仓")]}
    retain(s,t,{a:one,b:two})
    archive_form(s,t,b,2,"重签票序",revised)
    for revision, sheet in ((1,two),(2,revised)):
        for members in ([member(a),member(b,4,revision)],[member(b,4,revision),member(a)]):
            expected = expected_quote(members,{a:one,b:sheet},cut,receipts,paid,events=events)
            quote(s,t,members,cut,expected,"同票余款顺着签约次序走，各家再按自己的票序行序受偿")


def pool_extremes_follow_one_packing_through_all_insured_interests(s):
    t = "合卷/混包装箱"
    events = [receipt(1,RAW,4,(4,4)),receipt(2,CLEAR,4,(0,0)),
              mix(3,[row(RAW,4),row(CLEAR,4)],[row(LOT_A,4),row(LOT_B,4)])]
    prices = {"东收":("E",4,80),"西收":("W",4,80)}
    paid = {"东专":20,"西专":60}
    cut = ledger(s,t,events,prices,paid)
    sheets = {name:form([shipment(left,LOT_A,"东收",4),shipment(right,LOT_B,"西收",4)],
                         [cover("东专",left),cover("西专",right)])
              for name,left,right in [("海商","乙","甲"),("码头","甲","乙")]}
    retain(s,t,sheets)
    members = [member("海商"),member("码头")]
    expected = expected_quote(members,sheets,cut,prices,paid,events=events)
    quote(s,t,members,cut,expected,"全赔的一端取两箱的中间装法，两家须指着同一批实物")

    t = "合卷/二次拆装有报损"
    events = nested_events()
    prices = {"整板":("出口",11,71),"零货":("出口",1,31),"二程":("转运",4,49)}
    paid = {"联票":13,"联运":8}
    cut = ledger(s,t,events,prices,paid)
    # X receives product twice, S vanishes, a known clean piece has been scrapped.
    aa = shipment("二次进箱",X,"整板",3,2)
    bb = shipment("抽出件",Z,"整板",2,7)
    cc = shipment("留货",Y,"零货")
    dd = shipment("转运件",U,"二程",1,2)
    sheets = {"仓储":form([aa,cc],[cover("联票","二次进箱","留货")]),
              "联运":form([dd,bb],[cover("联运","转运件"),
                                       cover("联票","抽出件","转运件")]),
              "第三方":form([aa,bb],[cover("联运","抽出件","二次进箱")])}
    retain(s,t,sheets)
    members = [member("联运",2),member("仓储",3),member("第三方",7)]
    for order in (members,list(reversed(members))):
        expected = expected_quote(order,sheets,cut,prices,paid,events=events)
        quote(s,t,order,cut,expected,"按拆箱、已知报损和补入旧箱后仍同时成立的四箱点数出价",station=1)


def pool_witness_ties_are_decided_by_physical_marks(s):
    t = "合卷/实物和打印次序"
    x,y = ("\ue000","复仓"),("\U00010000","复仓")
    u,v = ("E","002"),("E","2")
    first_raw, second_raw = ("原仓","一"),("原仓","二")
    events = [
        receipt(1,first_raw,2,(1,1)),receipt(1,second_raw,2,(1,1)),
        mix(2,[row(first_raw,2)],[row(x,1),row(y,1)]),
        mix(3,[row(second_raw,2)],[row(u,1),row(v,1)]),
    ]
    receipts = {"系一":(x[0],1,10),"系二":(y[0],1,10),"次一":("E",1,2),"次二":("E",1,7)}
    cut = ledger(s,t,events,receipts,{})
    a,b = "第一稿","第二稿"
    xrow,yrow = shipment("先打印",y,"系二"),shipment("晚打印",x,"系一")
    sheets = {a:form([xrow,shipment("余料",u,"次一")]),
              b:form([yrow,shipment("上页末行",v,"次二"),{**xrow,"line":"另一张同货"}])}
    retain(s,t,sheets)
    members = [member(b,3),member(a)]
    expected = expected_quote(members,sheets,cut,receipts,{},events=events)
    quote(s,t,members,cut,expected,"金额两端各有并列，原仓批的先后与各家打印行次不同",wire="v1")
    renamed = {a:form([shipment("zz",y,"系二"),shipment("aa",u,"次一")]),
               b:form([shipment("00",x,"系一"),shipment("向前",v,"次二"),shipment("向后",y,"系二")])}
    for name, sheet in renamed.items():
        archive_form(s,t,name,2,"换行名",sheet)
    members = [member(a,1,2),member(b,3,2)]
    expected = expected_quote(members,renamed,cut,receipts,{},events=events)
    quote(s,t,members,cut,expected,"货主换行名、改递件先后后，分别重印低端和高端的实物去向",station=1)


def pool_registered_parties_and_three_old_cuts_select_their_own_evidence(s):
    t = "合卷/错时换单"
    _, baseline, _ = paired_handover(s,t,with_form=False)
    first = form([shipment("同名",LOT_A,"采购甲")],[cover(VOUCHER,"同名")])
    shared = form([shipment("同名",LOT_B,"采购乙")],[cover(VOUCHER,"同名")])
    a,b = "一零","零一"
    retain(s,t,{a:first,b:shared})
    archive_form(s,t,a,2,"签给另一箱",shared)
    call(s,t,"origin-record","晚到的点数归到原托运单",{"known":4,"replaces":"分箱"},
         book=BOOK,notice="交班补点",replaces="分箱",event=pair_mix(True))
    cost(s,t,3,"reprice","乙价减少",receipt="采购乙",minor="75")
    initial = [receipt(10,RAW,1,(1,1)),receipt(11,CLEAR,1,(0,0))]
    for version,sheet in ((2,shared),(1,first)):
        members = [member(a,2,version),member(b,3)]
        for os, cs, bs in ((3,2,0),(4,2,1),(3,3,1),(4,3,0)):
            when = {"origin":os,"cost":cs,"bank":bs}
            prices = {"采购甲":("E",1,40),"采购乙":("W",1,100 if cs==2 else 75)}
            evidence = initial + [pair_mix(force_b=os==4)]
            paid = {VOUCHER:40} if bs else {}
            doc = expected_quote(members,{a:sheet,b:shared},when,prices,paid,events=evidence)
            quote(s,t,members,when,doc,"申请人带来指定的合同版和三本账的交班位置",
                  station=(os+version)%2)
    quote(s,t,members,{**baseline,"cost":4},{"error":"recall_cut"},"报价带来尚未收文的采购位置",status=409)
    quote(s,t,members,{**baseline,"cost":1},{"error":"recall_evidence"},
          "在该截止这一方的采购原票尚未到柜",status=409)


def pool_bulk_release_leaves_one_limited_stock_for_many_parties(s):
    t = "合卷/大仓放行"
    lots = [("E",f"拣出{i}") for i in range(6)]
    release = ("E","整柜放行")
    events = [receipt(1,RAW,900000,(450001,450001)),
              mix(2,[row(RAW,900000)],[*(row(lot,2) for lot in lots),row(release,899987,(449994,449994))],
                  1,(1,1))]
    small1,small2,extra = ("E","补件01"),("E","补件1"),("E","加收")
    events += [receipt(3,small1,1,(0,0)),receipt(4,small2,1,(0,0)),receipt(5,extra,5,(0,0))]
    receipts = {"拣货票":("E",12,293),"邻件":("E",2,19),"续票":("E",5,40)}
    paid = {"分票甲":44,"分票乙":39}
    cut = ledger(s,t,events,receipts,paid)
    names = ["票主东","票主西","共同承运"]
    def papers(indices):
        return [shipment(f"箱{i}",lots[i],"拣货票",2,2*i) for i in indices]
    sheets = {
        names[0]:form(papers([0,2,3,5]),[cover("分票甲","箱2","箱5"),cover("分票乙","箱0")]),
        names[1]:form(papers([0,1,3,4]),[cover("分票甲","箱3","箱0","箱1"),cover("分票乙","箱4")]),
        names[2]:form(papers(range(6)),[cover("分票乙","箱5","箱1","箱4"),cover("分票甲","箱2")]),
    }
    retain(s,t,sheets)
    members = [member(name,w) for name,w in zip(names,[1,3,2])]
    # The counted and released container and the controlled scrap leave precisely six marked pieces.
    # All distributions among the six physically separate two-piece boxes are attainable here.
    legal = [v for v in product(range(3),repeat=6) if sum(v)==6]
    doc = expected_quote(members,sheets,cut,receipts,paid,vectors=legal)
    quote(s,t,members,cut,doc,"六箱合计十二件，多家共有，整柜已放行件和报损件不能再次摊入")
    five = form(papers(range(5)))
    extra_pair = form([shipment("补件一",small1,"邻件"),shipment("补件二",small2,"邻件",offset=1)])
    archive_form(s,t,names[2],2,"另开五箱",five)
    archive_form(s,t,"外来席",1,FIRST,extra_pair)
    quote(s,t,[member(names[2],1,2),member("外来席")],cut,{"error":"pool_mismatch"},
          "实物共十二件但分装为七个合法仓批",status=409)
    over = form([shipment("加货",extra,"续票",5)])
    archive_form(s,t,"另批",1,FIRST,over)
    quote(s,t,[member(names[0]),member("另批")],cut,{"error":"pool_mismatch"},
          "五个实物箱均有票，但合拢为十三件",status=409)


CASES = (pool_cross_filed_goods_have_one_real_purchase_interval,
         pool_one_physical_cent_is_divided_once_at_its_ticket_position,
         pool_shared_vouchers_follow_the_endorsement_chain,
         pool_extremes_follow_one_packing_through_all_insured_interests,
         pool_witness_ties_are_decided_by_physical_marks,
         pool_registered_parties_and_three_old_cuts_select_their_own_evidence,
         pool_bulk_release_leaves_one_limited_stock_for_many_parties)
