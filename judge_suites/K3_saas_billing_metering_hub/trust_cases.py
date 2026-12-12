"""Bank passbooks originate either at the sales counter or from a documented paper archive."""
from contextlib import closing
import json
import sqlite3

import pytest


def expect(actual, expected, action):
    assert actual == expected


class Desk:
    def __init__(self, tenant, first, second, filename):
        self.tenant, self.first, self.second, self.file = tenant, first, second, filename

    def send(self, action, data=None, *, station=0, version="v3"):
        desk = self.second if station else self.first
        return desk("POST", f"/trust/{version}/{action}", {"tenant": self.tenant, "book":"bank", **(data or {})})

    def sale(self, op, **data):
        return self.first("POST", "/counter/"+op, dict(tenant=self.tenant,**data))


@pytest.fixture
def trust_site(request,shared_counters):
    first,second,file=shared_counters
    site=Desk(request.node.name,first,second,file)
    expect(site.sale("enroll",plan="Field")[0],201,"enroll")
    return site


def row(key, amount, group="A", rank=0, weight="1"):
    return dict(invoice=key,original=str(amount),group=group,rank=rank,weight=weight)


def encoded(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def history(site, terms, rows=(), book="bank"):
    with closing(sqlite3.connect(site.file)) as db, db:
        db.execute("INSERT INTO trust_book VALUES(?,?,?)",(site.tenant,book,encoded(terms)))
        db.executemany("INSERT INTO trust_pledge VALUES(?,?,?)",[(site.tenant,line["invoice"],book) for line in terms])
        for serial,(intent, allocation) in enumerate(rows,1):
            ticket=intent["ticket"]
            receipt=dict(book=book,ticket=ticket,serial=serial,day=intent["day"],allocation=alloc(allocation))
            db.execute("INSERT INTO trust_events VALUES(?,?,?,?,?,?)",
                       (site.tenant,book,serial,ticket,encoded(intent),encoded(receipt)))


def charge(site, key, month, quantity):
    expect(site.sale("usage",id=key+"/读",at=month+"-10T12:00:00Z",qty=quantity)[0],201,"usage")
    status, slip=site.sale("issue",id=key,period=month)
    expect(status,201,"issue")
    return str(slip["cents"])


def remit(ticket, amount, day="2026-03-10", groups=("A",)):
    return dict(kind="post",ticket=ticket,amount=str(amount),day=day,groups=list(groups))


def returned(ticket, amount, parent, day="2026-03-25"):
    return dict(kind="return",ticket=ticket,amount=str(amount),day=day,parent=parent)


def commit(site, event, **kwargs):
    return site.send(event["kind"],{k:v for k,v in event.items() if k!="kind"},**kwargs)


def alloc(pairs):
    return [{"invoice": k,"minor":str(v)} for k,v in pairs]


def accepted(site, event, serial, amounts):
    reply=dict(book="bank",ticket=event["ticket"],day=event["day"],serial=serial,allocation=alloc(amounts))
    expect(commit(site,event),(201,reply),event["kind"])
    return reply


def terms(rows):
    return [{k:v for k,v in line.items() if k!="original"} for line in rows]


def balances(site, day, cut, expected):
    status, doc=site.send("view",dict(day=day,cut=cut),station=1)
    expect(status,200,"view")
    lines=[{"invoice":id,"paid":str(paid),"due":str(due)} for id,paid,due in expected]
    want=dict(book="bank",day=day,cut=cut,lines=lines,paid=str(sum(x[1] for x in expected)),due=str(sum(x[2] for x in expected)))
    expect(doc,want,"view")


def test_trust_live_terms(trust_site):
    """跨月发票和银行签条按原票额对齐，营业作废后仍能重印首次签件。"""
    s=trust_site
    a=charge(s,"01","2026-01",7);b=charge(s,"1","2026-02",11)
    lines=[row("01",a,rank=0,weight="3"),row("1",b,rank=1,weight="7")]
    expected=dict(book="bank",lines=lines)
    expect(s.send("open",dict(lines=list(reversed(terms(lines))))),(201,expected),"open")
    expect(s.sale("void",id="01")[0],200,"void")
    expect(s.send("open",dict(lines=terms(lines)),station=1),(200,expected),"open")
    changed=terms(lines);changed[1]["weight"]="6"
    expect(s.send("open",dict(lines=changed)),(409,{"error":"trust_conflict"}),"open")


def test_trust_failed_pledge_is_atomic(trust_site):
    """多票签押在最后一张遇到已押票，前一张仍能拿去另开一簿。"""
    s=trust_site
    charge(s,"a","2026-01",5);charge(s,"z","2026-02",6)
    a,z=terms([row("a",10),row("z",10)])
    expect(s.send("open",dict(book="一",lines=[z]))[0],201,"open")
    expect(s.send("open",dict(book="二",lines=[a,z])),(409,{"error":"trust_pledged"}),"open")
    expect(s.send("open",dict(book="三",lines=[a]))[0],201,"open")


def test_trust_saturated_redistribution(trust_site):
    """大权重的小票填满后，其余未到顶的签条须重新分配。"""
    s=trust_site;history(s,[row("a",2,weight="10"),row("b",4,weight="4"),row("c",30,weight="3"),row("d",30,weight="1")])
    accepted(s,remit("分",19),1,[("a",2),("b",4),("c",10),("d",3)])


def test_trust_exact_ties(trust_site):
    """相近的大权重只差一个单位，余分按精确余数和原票号处理。"""
    s=trust_site;history(s,[row("é",100,weight="9007199254740992"),row("z",100,weight="9007199254740993"),row("é",100,weight="9007199254740992")])
    accepted(s,remit("大权重",1),1,[("z",1)])
    accepted(s,remit("相邻",2),2,[("é",1),("z",1)])


def test_trust_group_and_rank(trust_site):
    """获准组内先清旧档，未获准组的低档发票不能吃掉后档的钱。"""
    s=trust_site;history(s,[row("a",3,"A"),row("b",100,"B"),row("c",9,"C",1)])
    accepted(s,remit("银行",8,groups=("C","A")),1,[("a",3),("c",5)])
    balances(s,"2026-03-10",1,[("a",3,0),("b",0,100),("c",5,4)])


def test_trust_return_refers_to_original(trust_site):
    """两笔来款共用发票时，退款只从指定原款实际销过的行退回。"""
    s=trust_site
    history(s,[row("a",30),row("b",30),row("c",20,"C")],[(remit("p",9),[("a",5),("b",4)]),(remit("q",6,groups=("C",)),[("c",6)])])
    accepted(s,returned("r1",3,"p"),3,[("b",-3)])
    accepted(s,returned("r2",3,"p"),4,[("a",-2),("b",-1)])


def test_trust_return_time_and_reference(trust_site):
    """早于原款的退票不挂账，修正营业日可沿用票号。"""
    s=trust_site;history(s,[row("a",30)],[(remit("p",9),[("a",9)])])
    expect(commit(s,returned("r",2,"p","2026-03-01")),(409,{"error":"trust_return"}),"return")
    expect(commit(s,returned("r",10,"p")),(409,{"error":"trust_return"}),"return")
    accepted(s,returned("r",2,"p"),2,[("a",-2)])


def test_trust_backdated_refusal_and_reuse(trust_site):
    """补早款若挤掉后来已受理的销款，两个时点都不动，失败号可再用。"""
    s=trust_site;history(s,[row("a",10)],[(remit("先收到",7,"2026-03-20"),[("a",7)])])
    expect(commit(s,remit("迟到",5,"2026-03-10")),(409,{"error":"trust_history"}),"post")
    balances(s,"2026-03-31",1,[("a",7,3)])
    accepted(s,remit("迟到",3,"2026-03-10"),2,[("a",3)])


def test_trust_changed_allocation_and_frozen_slip(trust_site):
    """补录改变后来一笔的逐票归属，重打小票和按今日所知查账各认自己的数。"""
    s=trust_site
    p=remit("先收到",10,"2026-03-12",("A","B"))
    history(s,[row("a",5,"A"),row("b",30,"B")],[(p,[("a",5),("b",5)])])
    accepted(s,remit("迟收到",5,"2026-03-01"),2,[("a",5)])
    status,copy=s.send("copy",dict(ticket="先收到"),station=1)
    expect((status,copy["allocation"]),(200,alloc([("a",5),("b",5)])),"copy")
    accepted(s,returned("退原款",7,"先收到"),3,[("b",-7)])
    balances(s,"2026-03-31",3,[("a",5,0),("b",3,27)])


def test_trust_semantic_replay_over_wire(trust_site):
    """换柜、换别名和调换组名顺序后重放仍取得原编号；撞同义字段应整张拒收。"""
    s=trust_site;p=remit(" 01 ",5,groups=("A","B"))
    history(s,[row("a",20),row("b",20,"B")],[(p,[("a",3),("b",2)])])
    old=dict(account=s.tenant,folio="bank",slip=" 01 ",minor="5",day=p["day"],groups=["B","A"])
    expect(s.second("POST","/trust/v1/post",old),
           (200,dict(book="bank",serial=1,ticket=" 01 ",day=p["day"],allocation=alloc([("a",3),("b",2)]))),"post")
    expect(s.first("POST","/trust/v1/post",{**old,"amount":"5"}),(422,{"error":"trust_packet"}),"post")
    expect(commit(s,{**p,"amount":"6"}),(409,{"error":"trust_conflict"}),"post")


def test_trust_dual_cutoff(trust_site):
    """相同营业日、不同收件界限可分别重打，超前界限不能代入最新值。"""
    s=trust_site
    history(s,[row("a",40)],[(remit("先收",8,"2026-03-22"),[("a",8)]),(remit("晚收",2,"2026-03-05"),[("a",2)])])
    balances(s,"2026-03-10",1,[("a",0,40)])
    balances(s,"2026-03-10",2,[("a",2,38)])
    balances(s,"2026-03-22",1,[("a",8,32)])
    expect(s.send("view",dict(day="2026-03-31",cut=3)),(409,{"error":"trust_cut"}),"view")


def test_trust_bridge_backdated_shift(trust_site):
    """双期差异分开列营业变化、晚到款和两者共同改变的逐票归属。"""
    s=trust_site;p=remit("L",10,"2026-03-20",("A","B"));q=remit("E",5,"2026-03-01")
    history(s,[row("a",5,"A"),row("b",30,"B")],[(p,[("a",5),("b",5)]),(q,[("a",5)])])
    expect(s.send("bridge",dict(start="2026-03-10",end="2026-03-31",oldCut=1,newCut=2)),
           (200,dict(book="bank",lines=[
               dict(invoice="a",opening="0",business="5",late="5",overlap="-5",closing="5"),
               dict(invoice="b",opening="0",business="5",late="0",overlap="5",closing="10")])), "bridge")


def test_trust_same_day_provenance(trust_site):
    """同日收件按正式序号先后入账。退款回到原票，多次重印不复活已退款。"""
    s=trust_site;d="2026-03-01"
    history(s,[row("a",3),row("b",20)],[(remit("p",6,d),[("a",3),("b",3)]),
                                          (returned("r",2,"p",d),[("b",-2)])])
    accepted(s,remit("q",2,d),3,[("b",2)])
    status,slip=commit(s,returned("r",2,"p",d))
    expect((status,slip["serial"],slip["allocation"]),(200,2,alloc([("b",-2)])),"return")
    balances(s,d,3,[("a",3,0),("b",3,17)])


def test_trust_wide_archived_funds(trust_site):
    """整分大于网页可精确表示的整数时，签条、销款与余欠可逐分核对。"""
    s=trust_site;n=9007199254740993
    history(s,[row("a",n),row("b",n)])
    accepted(s,remit("银行大额",n+2),1,[("a",(n+3)//2),("b",(n+1)//2)])
    balances(s,"2026-03-10",1,[("a",(n+3)//2,n-(n+3)//2),("b",(n+1)//2,n-(n+1)//2)])


def test_trust_two_tellers_race(trust_site):
    """两台柜机争收最后一笔钱，成功票与收件序号一一对应。"""
    from concurrent.futures import ThreadPoolExecutor
    s=trust_site;history(s,[row("a",10)])
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(commit,s,remit("A"+str(i),8),station=i) for i in range(2)]
        replies=[f.result() for f in futures]
    expect(sorted(status for status,_ in replies),[201,409],"post")
    expect(next(b for c,b in replies if c==409),{"error":"trust_capacity"},"post")
    balances(s,"2026-03-10",1,[("a",8,2)])


def test_trust_operating_book_stays_separate(trust_site):
    """从营业柜开票到银行回款、退票、重印，营业应收与银行余欠各自守恒。"""
    s=trust_site;a=charge(s,"主票","2026-01",10); b=charge(s,"次票","2026-02",10)
    operating=s.sale("book")
    lines=[row("主票",a),row("次票",b)]
    expect(s.send("open",dict(lines=terms(lines)))[0],201,"open")
    accepted(s,remit("入",7),1,[("主票",4),("次票",3)])
    accepted(s,returned("退",4,"入"),2,[("主票",-1),("次票",-3)])
    balances(s,"2026-03-31",2,[("主票",3,int(a)-3),("次票",0,int(b))])
    expect(s.sale("book"),operating,"book")
