"""Separate shifts use a previously signed paper when the case starts after signing."""
from contextlib import closing
import copy
import json
import sqlite3


CASES = []


def shift(fn):
    CASES.append(fn)
    return fn


def expect(actual, expected, action):
    assert actual == expected


def depot(s, t):
    expect(s.send("open", {"tenant": t})[0], 200, "open")


def post(s, action, t, *, station=0, version="v3", **body):
    return s.send(action, dict(tenant=t, **body), version, station)


def result(s, action, t, **fields):
    status, value = post(s, action, t, **fields)
    expect(status, 200, action)
    return value


def visit(ticket, choices, start=0, end=1, priority=5, **kw):
    return dict(ticket=ticket, subject=ticket, choices=list(choices), **{"from":start, "until":end},
                **{"priority":priority, "lane":"all", **kw})


def plan(rooms, visits, generation=0, cut=0):
    return dict(generation=generation, cut=cut, rooms=[dict(room=r, slots=x) for r,x in rooms.items()], visits=visits)


def sheet(assigned, free, *, blocked=(), generation=0, cut=0, **extra):
    return dict(generation=generation, cut=cut, assigned=[dict(ticket=t,room=r) for t,r in assigned],
                free=free, blocked=list(blocked), **extra)


def encode(item):
    return json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",",":"))


def old_book(s, t, rooms=None, visits=None, assigned=None):
    depot(s,t)
    rooms = rooms or {"A":[1,1],"B":[1,1]}
    if visits is None:
        visits = [visit("a","AB",0,2), visit("b","AB",0,2)]
    if assigned is None:
        assigned = [("a","A"),("b","B")]
    rows = [dict(ticket=v["ticket"],subject=v["subject"],choices=sorted(v["choices"]),start=v["from"],
                 end=v["until"],lane=v["lane"],priority=v["priority"],line=v.get("line")) for v in visits]
    rows.sort(key=lambda v:(v["priority"],v["ticket"]))
    packet = dict(generation=0,cut=0,rooms=rooms,visits=rows)
    free = copy.deepcopy(rooms)
    chosen = dict(assigned)
    for v in rows:
        for tick in range(v["start"],v["end"]):
            free[chosen[v["ticket"]]][tick] -= 1
    hardcopy = sheet(assigned, free, book="desk", edition=1)
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("INSERT INTO watch_original VALUES(?,?,?,?,?)",(t,"desk",encode(packet),encode(rows),encode(rooms)))
        db.execute("INSERT INTO watch_edition VALUES(?,?,?,?)",(t,"desk",1,encode(hardcopy)))
    return hardcopy


def notices(s, t, rows):
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.executemany("INSERT INTO watch_notice VALUES(?,?,?,?,?,?,?,?)",[(t,*x) for x in rows])


def move(s,t,key,ed,moves,**kw):
    return post(s,"watchTransfer",t,request=key,book="desk",expect=ed,
                moves=[dict(ticket=k,room=v) for k,v in moves],**kw)


@shift
def watch_path_requires_future_seat(s):
    """整班排席时先照顾将来只能去同一房的人，两段交接用到同一房号。"""
    t="值班窗-排班"; depot(s,t)
    p=plan({"A":[1,1,1],"B":[1,1,1],"C":[1,1,1]},[
        visit("甲","AB",0,2,1), visit("乙","A",1,3,2), visit("丁","BC",2,3,4,line="晨"),
        visit("丙","C",0,1,3,line="晨")])
    expected=sheet([("甲","B"),("乙","A"),("丙","C"),("丁","C")],{"A":[1,0,0],"B":[0,0,1],"C":[0,1,0]})
    expect(result(s,"watchPreview",t,packet=p),expected,"watchPreview")


@shift
def watch_seam_and_priority(s):
    """相邻班不抢最后一个座，票号不按界面行序排。"""
    t="值班窗-顺序"; depot(s,t)
    p=plan({"南":[1,1],"北":[1,1]},[visit("é",["南","北"],1,2),visit("é",["南","北"],1,2),visit("早",["北"],0,1)])
    expect(result(s,"watchPreview",t,packet=p)["assigned"],[{"ticket":k,"room":v} for k,v in [("é","北"),("é","南"),("早","北")]],"watchPreview")


@shift
def watch_archived_cohort(s):
    """晋级后按旧发布代筛客户，同组未命中人员不占座。"""
    t="值班窗-客户"; depot(s,t)
    result(s,"publish",t,request="release",expect=0,config={},weight=9999,salt="east")
    result(s,"rollout",t,request="up",expect=1,release=1,weight=10000)
    rows=[visit("看候选","B",lane="candidate",line="gate"),visit("看稳定","A",lane="stable",line="gate")]
    p=plan({"A":[1],"B":[1]},rows,generation=1)
    expect(result(s,"watchPreview",t,packet=p)["assigned"],[dict(ticket="看候选",room="B")],"watchPreview")
    p["generation"]=2
    expect(result(s,"watchPreview",t,packet=p)["assigned"],[dict(ticket="看稳定",room="A")],"watchPreview")


@shift
def watch_irreducible_block(s):
    """两组人同时缺座时，退回能解释同一处冲突的一组票。"""
    t="值班窗-退单"; depot(s,t)
    visits=[visit(k,r,priority=i) for i,(k,r) in enumerate([("a","A"),("b","A"),("c","B"),("d","B"),("e","C")])]
    p=plan({"A":[1],"B":[1],"C":[1]},visits)
    expect(result(s,"watchPreview",t,packet=p),sheet([],{"A":[1],"B":[1],"C":[1]},blocked=["a","b"]),"watchPreview")
    expect(post(s,"watchSeal",t,book="reuse",packet=p),(409,{"error":"watch_blocked"}),"watchSeal")
    p["visits"]=[visits[0]]
    expect(result(s,"watchSeal",t,book="reuse",packet=p)["edition"],1,"watchSeal")


@shift
def watch_interval_without_common_room(s):
    """逐班看都有空座，但跨班的观察人须坐同一间。"""
    t="值班窗-两端"; depot(s,t)
    p=plan({"A":[1,0],"B":[0,1]},[visit("全程","AB",0,2)])
    expect(result(s,"watchPreview",t,packet=p)["blocked"],["全程"],"watchPreview")


@shift
def watch_notice_effective_cut(s):
    """事故改报移到另一席室后，老收件号仍能重算当班底数。"""
    t="值班窗-减席"; depot(s,t)
    notices(s,t,[(1,"X",1,"A",0,2,2),(2,"Y",1,"A",1,5,2),(3,"X",2,"B",0,1,1),(4,"Y",2,"A",0,2,0)])
    p=plan({"A":[3,3],"B":[2,2]},[])
    for cut, expected in [(2,{"A":[1,0],"B":[2,2]}),(3,{"A":[3,1],"B":[1,2]}),(4,{"A":[3,3],"B":[1,2]})]:
        expect(result(s,"watchPreview",t,packet={**p,"cut":cut})["free"],expected,"watchPreview")
    expect(post(s,"watchPreview",t,packet={**p,"cut":5}),(409,{"error":"watch_cut"}),"watchPreview")


@shift
def watch_notice_race_and_revision(s):
    """两台柜机改报同一事故，失败的那张通知不会占下一个收件序号。"""
    t="值班窗-两柜"; depot(s,t)
    body={"tenant":t,"note":"相邻","room":"A","from":0,"until":2,"loss":1,"expect":0}
    outcomes=s.simultaneous([("watchNotice",dict(body),"v3",i) for i in range(2)])
    expect(sorted(code for code,_ in outcomes),[200,409],"watchNotice")
    expect(next(v for c,v in outcomes if c==409),{"error":"watch_stale"},"watchNotice")
    expect(result(s,"watchNotice",t,**{k:v for k,v in dict(body,expect=1,loss=0).items() if k!="tenant"}),
           {"note":"相邻","cut":2,"revision":2},"watchNotice")


@shift
def watch_reordered_seal(s):
    """纸单换行重送先取原签回执，另一次调席不影响原件。"""
    t="值班窗-重签"; original=old_book(s,t)
    p=plan({"B":[1,1],"A":[1,1]},[visit("b","BA",0,2),visit("a","BA",0,2)])
    expect(result(s,"watchSeal",t,book="desk",packet=p),original,"watchSeal")
    p["visits"][0]["priority"]=1
    expect(post(s,"watchSeal",t,book="desk",packet=p),(409,{"error":"watch_conflict"}),"watchSeal")


@shift
def watch_swap_across_prints(s):
    """两席已满时允许整组互换。两柜和重连后的原印、副印各有自己的版。"""
    t="值班窗-换席"; first=old_book(s,t)
    code,res=move(s,t,"换座",1,[("a","B"),("b","A")]);expect(code,200,"watchTransfer")
    expected=sheet([("a","B"),("b","A")],{"A":[0,0],"B":[0,0]},book="desk",edition=2)
    expect(res,expected,"watchTransfer")
    s.restart(1)
    expect(result(s,"watchPrint",t,book="desk",edition=1,station=1),first,"watchPrint")
    expect(result(s,"watchPrint",t,book="desk",station=1),expected,"watchPrint")


@shift
def watch_failed_transfer_retry(s):
    """一半能办的换席整张退回，可以沿用原号交一张完整的新单。"""
    t="值班窗-原子"; first=old_book(s,t)
    expect(move(s,t,"回单",1,[("a","B")]),(409,{"error":"watch_moves"}),"watchTransfer")
    expect(result(s,"watchPrint",t,book="desk"),first,"watchPrint")
    expect(move(s,t,"回单",1,[("a","B"),("b","A")])[0],200,"watchTransfer")


@shift
def watch_transfer_receipt_first(s):
    """重复调席即使修订过期也取得原先回执；同号不能换内容。"""
    t="值班窗-重送"; old_book(s,t)
    pair=[("a","B"),("b","A")]
    first=move(s,t,"01",1,pair)
    expect(first[0],200,"watchTransfer")
    expect(move(s,t,"02",2,[("a","A"),("b","B")])[0],200,"watchTransfer")
    expect(move(s,t,"01",99,list(reversed(pair)),station=1),first,"watchTransfer")
    expect(move(s,t,"01",3,[("a","A")]),(409,{"error":"watch_conflict"}),"watchTransfer")


@shift
def watch_transfer_protects_line(s):
    """分两班同组交接时，即使席数足够也不可只搬后一人。"""
    t="值班窗-交接"
    old_book(s,t,{"A":[1,1],"B":[1,1]},[visit("a","AB",0,1,line="x"),visit("b","AB",1,2,line="x")],[("a","A"),("b","A")])
    expect(move(s,t,"一次",1,[("b","B")]),(409,{"error":"watch_moves"}),"watchTransfer")


@shift
def watch_relief_keeps_posted_positions(s):
    """临时排班以指定版为起点，保留已经换过的座位。"""
    t="值班窗-原岗"; old_book(s,t)
    changed=sheet([("a","B"),("b","A")],{"A":[0,0],"B":[0,0]},book="desk",edition=2)
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("INSERT INTO watch_edition VALUES(?,?,?,?)",(t,"desk",2,encode(changed)))
    expected=dict(changed,moved=[])
    expect(result(s,"watchRelief",t,book="desk",cut=0,edition=2),expected,"watchRelief")


@shift
def watch_relief_occupancy_cost(s):
    """同样要动一人时先挪占班少的那张，副本保持已签原位。"""
    t="值班窗-占班"; rooms={"A":[2,2],"B":[2,2]}
    orig=old_book(s,t,rooms,[visit("短","AB",0,1,1),visit("长","AB",0,2,2)],[("短","A"),("长","A")])
    notices(s,t,[(1,"停一席",1,"A",0,1,1)])
    reply=result(s,"watchRelief",t,book="desk",cut=1)
    expect(reply,sheet([("短","B"),("长","A")],{"A":[0,1],"B":[1,2]},book="desk",edition=1,cut=1,moved=["短"]),"watchRelief")
    expect(result(s,"watchPrint",t,book="desk"),orig,"watchPrint")


@shift
def watch_relief_pinned_evidence(s):
    """固定席打破可行性时，冲突单仍能指出究竟哪几张旧票无法挪动。"""
    t="值班窗-固定"
    old_book(s,t,{"A":[2],"B":[2]},[visit("a","AB"),visit("b","AB")],[("a","A"),("b","A")])
    notices(s,t,[(1,"停一席",1,"A",0,1,1)])
    reply=result(s,"watchRelief",t,book="desk",cut=1,pinned=["a","b"])
    expect(reply,sheet([],{"A":[1],"B":[2]},book="desk",edition=1,cut=1,moved=[],blocked=["a","b"]),"watchRelief")


@shift
def watch_legacy_shift_end_to_end(s):
    """三代柜台从减席、签排、回放到应急打印，查的是同一张单。"""
    t="值班窗-整班"; depot(s,t)
    status,receipt=s.send("watchNotice",dict(project=t,note="窗",room=" A",**{"from":0,"until":1},loss=1,if_generation=0),"v2",0)
    expect((status,receipt),(200,dict(note="窗",revision=1,cut=1)),"watchNotice")
    p=plan({" A":[1],"A":[1]},[visit("é",[" A","A"])],cut=1)
    expected=sheet([("é","A")],{" A":[0],"A":[0]},book="01",edition=1,cut=1)
    expect(s.send("watchSeal",dict(namespace=t,book="01",packet=p),"v1",1),(200,expected),"watchSeal")
    expect(result(s,"watchRelief",t,book="01",cut=0,pinned=["é"]),dict(expected,cut=0,free={" A":[1],"A":[0]},moved=[]),"watchRelief")


def archived_target(s,t,first,positions,free):
    target=dict(first,assigned=[dict(ticket=a,room=b) for a,b in positions],free=free,edition=2)
    with closing(sqlite3.connect(s.env["SERVICE_DB"])) as db, db:
        db.execute("INSERT INTO watch_edition VALUES(?,?,?,?)",(t,"desk",2,encode(target)))


@shift
def watch_passage_needs_temporary_room(s):
    """同一份已签对调分步搬时，两间满房之间需要用到原单允许的过渡席。"""
    t="值班窗-过渡";rooms={"A":[1],"B":[1],"C":[1]}
    first=old_book(s,t,rooms,[visit("a","ABC"),visit("b","AB")],[("a","A"),("b","B")])
    archived_target(s,t,first,[("a","B"),("b","A")],first["free"])
    actual=result(s,"watchPassage",t,book="desk",edition=1,target=2)
    expect(actual,dict(book="desk",source=1,target=2,possible=True,distance=3,steps=[
        dict(tickets=["a"],room="C"),dict(tickets=["b"],room="A"),dict(tickets=["a"],room="B")]),"watchPassage")


@shift
def watch_passage_sealed_but_unreachable(s):
    """起终两版都签得下，同一刻只能搬一组时可能没有通路。"""
    t="值班窗-堵住";first=old_book(s,t)
    archived_target(s,t,first,[("a","B"),("b","A")],first["free"])
    expect(result(s,"watchPassage",t,book="desk",edition=2,target=1),
           dict(book="desk",source=2,target=1,possible=False,distance=None,steps=[]),"watchPassage")


@shift
def watch_passage_moves_whole_line(s):
    """同组分属两个班时也要一同搬，腾座要按每班人数核算。"""
    t="值班窗-组搬"
    visits=[visit("a","AB",0,1,line="值"),visit("b","AB",1,2,line="值"),visit("c","AB",0,1)]
    first=old_book(s,t,{"A":[1,1],"B":[2,1]},visits,[("a","A"),("b","A"),("c","B")])
    archived_target(s,t,first,[("a","B"),("b","B"),("c","A")],{"A":[0,1],"B":[1,0]})
    got=result(s,"watchPassage",t,book="desk",edition=1,target=2)
    expect(got["steps"],[dict(tickets=["a","b"],room="B"),dict(tickets=["c"],room="A")],"watchPassage")


@shift
def watch_passage_tied_routes(s):
    """等长的临时路线按班序和房号出单，来回查询不产生新版。"""
    t="值班窗-并道";rooms={k:[1] for k in "ABCD"}
    first=old_book(s,t,rooms,[visit("a","ABCD"),visit("b","ABCD")],[("a","A"),("b","B")])
    archived_target(s,t,first,[("a","B"),("b","A")],first["free"])
    got=result(s,"watchPassage",t,book="desk",edition=1,target=2)
    expect(got["steps"],[dict(tickets=["a"],room="C"),dict(tickets=["b"],room="A"),dict(tickets=["a"],room="B")],"watchPassage")
    expect(result(s,"watchPrint",t,book="desk")["edition"],2,"watchPrint")
