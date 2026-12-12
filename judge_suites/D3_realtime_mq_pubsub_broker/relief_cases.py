from itertools import combinations, product
from random import Random
from client import Client, accepted, burst, same

SCOPE = {"lane":"运单","group":"夜班"}


def ask(c,op,**raw):
    return c.call(op,**{**SCOPE,**raw})


def err(reply,code):
    same(reply.get("code"),code,getattr(reply,"operation",""),("code",))
    same(reply.get("ok"),False,getattr(reply,"operation",""),("ok",))


def member(key,rack="R",slots=1,tags=("red",)):
    return dict(id=key,rack=rack,slots=slots,tags=list(tags))


def row(seq,key,state="ready",attempt=0,generation=0,owner=None,until=None,due=None):
    return dict(seq=seq,key=key,state=state,attempt=attempt,generation=generation,owner=owner,until=until,due=due)


def shard(key,keys,tag="red",copies=1):
    return dict(id=key,tag=tag,keys=keys,copies=copies)


def rota(c,members,id="R"):
    return accepted(ask(c,"boardRoster",roster=id,members=members))


def tape(c,rows,now=10,id="T"):
    return accepted(ask(c,"boardTape",tape=id,now=now,rows=rows))


def plan(c,shards,id="P",source=None,parent=None,roster="R"):
    return ask(c,"boardPlan",plan=id,parent=parent,source=source or {"tape":"T"},
               roster=roster,shards=shards)


def root(c,members,rows,shards):
    rota(c,members); tape(c,rows)
    return accepted(plan(c,shards))


def pair(shard,member,op="take"):
    return dict(shard=shard,member=member,op=op)


def step(c,actions,base=0,now=10,ticket="act",id="P"):
    return ask(c,"boardStep",actions=actions,base=base,now=now,ticket=ticket,plan=id)


def seal(c,base,id="P"):
    return ask(c,"boardSeal",plan=id,base=base)


def picks(receipt):
    return {r["shard"]:r["members"] for r in receipt["placements"]}


def board_receiving_archive(db):
    with Client(db) as c:
        members=[member("𐀀",tags=["r","b"]),member("私",tags=["a"])]
        old=rota(c,members)
        same([r["id"] for r in old["members"]],["私","𐀀"])
        same(rota(c,[members[1],{**members[0],"tags":["b","r"]}]),old)
        err(ask(c,"boardRoster",roster="R",members=members[:1]),"CONFLICT")
        a=row(8,"a","leased",attempt=1,owner="old",until=11)
        err(ask(c,"boardTape",tape="T",now=11,rows=[a]),"INVALID")
        err(ask(c,"boardTape",tape="T",now=10,rows=[row(9,"late","delayed",due=10)]),"INVALID")
        saved=tape(c,[a,row(2,"z")])
        same([r["seq"] for r in saved["rows"]],[2,8])
        same(tape(c,saved["rows"]),saved)


def board_shared_worker_displacement(db):
    with Client(db) as c:
        receipt=root(c,[member("a","r1",1,["red","blue"]),member("b","r2",1,["red"])],
                     [row(2,"x"),row(3,"y")],[shard("a",["x"]),shard("b",["y"],"blue")])
        same((picks(receipt),receipt["filled"]),({"a":["b"],"b":["a"]},2))


def board_rack_diversity_and_shortage(db):
    with Client(db) as c:
        receipt=root(c,[member("z","one"),member("x","one"),member("y","two")],
                     [row(2,"x"),row(4,"y")],[shard("one",["x"],copies=2),shard("two",["y"],copies=2)])
        same(picks(receipt),{"one":["x","y"],"two":["z"]})
        same([x["missing"] for x in receipt["placements"]],[0,1])


def board_floor_and_cover(db):
    with Client(db) as c:
        rota(c,[member("w")]); tape(c,[row(1,"before","acked"),row(3,"later","dead"),
                                        row(7,"last","acked"),row(8,"empty","acked")])
        err(plan(c,[shard("A",["before"])]),"COVERAGE")
        err(plan(c,[shard("A",["later","later"])]),"COVERAGE")
        err(plan(c,[shard("A",["later","unseen"])]),"COVERAGE")
        good=accepted(plan(c,[shard("A",["last","later","before"]),shard("B",["empty"],copies=2)]))
        same([(r["floor"],r["work"],r["missing"]) for r in good["placements"]],[(1,1,0),(8,0,0)])


def board_oracle_for_combined_constraints(db):
    random=Random(80107)
    with Client(db) as c:
        letters=["a","b","c"]
        rows=[row(i+1,x) for i,x in enumerate(letters)]
        tape(c,rows)
        for run in range(7):
            staff=[member(x,str(random.randrange(2)),random.randint(1,2),
                          [key for key in letters if random.randrange(3)]) for x in ("h","q","t","w")]
            shards=[shard(x,[x],x,random.randint(1,2)) for x in letters]
            rota(c,staff,str(run))
            candidates=[]
            for sh in shards:
                usable=[m for m in staff if sh["tag"] in m["tags"]]
                sets=[list(choice) for size in range(sh["copies"]+1) for choice in combinations(usable,size)
                      if len({m["rack"] for m in choice})==len(choice)]
                candidates.append(sets)
            def objective(choice):
                sequence=[]
                for station,sh in zip(choice,shards):
                    sequence.extend([m["id"] for m in station]+["~"]*(sh["copies"]-len(station)))
                return (-sum(map(len,choice)),sequence)
            feasible=[choice for choice in product(*candidates) if all(
                sum(sum(m["id"]==worker["id"] for m in selected) for selected in choice)<=worker["slots"]
                for worker in staff)]
            best=min(feasible,key=objective)
            receipt=accepted(plan(c,shards,id=str(run),roster=str(run)))
            same([r["members"] for r in receipt["placements"]],[[m["id"] for m in selected] for selected in best])


def board_existing_owners_beat_name_tie(db):
    with Client(db) as c:
        pieces=[shard("A",["x"])]
        root(c,[member("z")],[row(1,"x")],pieces)
        err(plan(c,pieces,id="later",parent="P"),"PENDING")
        accepted(step(c,[pair("A","z")]))
        accepted(seal(c,1))
        rota(c,[member("a"),member("z")],"new")
        receipt=accepted(plan(c,pieces,id="later",parent="P",roster="new"))
        same((picks(receipt),receipt["retained"]),({"A":["z"]},1))
        same(accepted(ask(c,"boardState",plan="later"))["owners"],[{"shard":"A","member":"z"}])


def board_continuity_and_redrive(db):
    with Client(db) as c:
        original=[row(2,"head","acked",1),row(6,"delivery","dead",3)]
        root(c,[],original,[shard("A",["delivery"])]);accepted(seal(c,0))
        invalid=[[original[0]], [row(2,"head",attempt=1),original[1]],
                 [original[0],row(6,"delivery",attempt=1)], [*original,row(5,"hole")],
                 [original[0],row(6,"different","dead",3)]]
        for i,rows in enumerate(invalid):
            tape(c,rows,id=str(i))
            err(plan(c,[shard("A",["delivery"])],id="child",source={"tape":str(i)},parent="P"),"HISTORY")
        tape(c,[original[0],row(6,"delivery",generation=1)],id="redone")
        child=accepted(plan(c,[shard("A",["delivery"])],id="child",source={"tape":"redone"},parent="P"))
        same(child["placements"][0]["work"],1)


def board_foreign_lease_exact_expiry(db):
    with Client(db) as c:
        root(c,[member("new")],[row(1,"x","leased",1,0,"other",25)],[shard("A",["x"])])
        err(step(c,[pair("A","new")],now=24),"FENCE")
        before=accepted(ask(c,"boardState",plan="P"))
        same((before["owners"],before["version"]),([],0))
        result=accepted(step(c,[pair("A","new")],now=25))
        same((result["version"],result["now"]), (1,25))


def board_releases_and_atomic_retake(db):
    with Client(db) as c:
        pieces=[shard("A",["x"]),shard("B",["y"])]
        orig=[row(1,"x"),row(2,"y")]
        root(c,[member("old",slots=2)],orig,pieces)
        accepted(step(c,[pair("A","old"),pair("B","old")]))
        accepted(seal(c,1))
        rota(c,[member("new",slots=2)],"updated")
        tape(c,[orig[0],row(2,"y","leased",1,0,"old",30)],id="more")
        accepted(plan(c,pieces,id="after",parent="P",roster="updated",source={"tape":"more"}))
        err(step(c,[pair("A","new")],id="after"),"FENCE")
        actions=[pair("A","new"),pair("B","new"),pair("B","old","release"),pair("A","old","release")]
        err(step(c,actions,now=29,id="after"),"FENCE")
        snap=accepted(ask(c,"boardState",plan="after"))
        same((snap["version"],[r["member"] for r in snap["owners"]]),(0,["old","old"]))
        done=accepted(step(c,actions,now=30,id="after"))
        same([r["member"] for r in done["owners"]],["new","new"])


def board_dropped_partition_needs_release(db):
    with Client(db) as c:
        root(c,[member("m")],[row(1,"x")],[shard("old",["x"])])
        accepted(step(c,[pair("old","m")]));accepted(seal(c,1))
        tape(c,[row(1,"x","acked",1)],id="closed")
        accepted(plan(c,[],id="evening",parent="P",source={"tape":"closed"}))
        err(seal(c,0,id="evening"),"PENDING")
        accepted(step(c,[pair("old","m","release")],id="evening"))
        same(accepted(seal(c,1,id="evening"))["owners"],[])


def board_legacy_retry_and_log(db):
    with Client(db) as c:
        root(c,[member("m",slots=2)],[row(1,"x"),row(2,"y")],[shard("A",["x"]),shard("B",["y"])])
        actions=[pair("A","m"),pair("B","m")]
        old=accepted(step(c,actions,now=12))
        accepted(seal(c,1))
    with Client(db) as b:
        items=[{"desk":"m","partition":x,"mark":"IN"} for x in ["B","A"]]
        ticket=dict(channel=SCOPE["lane"],station=SCOPE["group"],sheet="P",bill="act",serial="000",tick="012",items=items)
        same(accepted(b.call("legacyBoardStep",**ticket)),old)
        err(b.call("legacyBoardStep",**{**ticket,"tick":"13"}),"CONFLICT")
        err(b.call("legacyBoardStep",**{**ticket,"serial":"0x"}),"INVALID")
        first=accepted(ask(b,"boardLog",plan="P",limit=1))
        same((first["next"],first["rows"][0]["actions"]),(1,actions))
        end=accepted(ask(b,"boardLog",plan="P",after=1,limit=1))
        same((end["next"],end["rows"][0]),(None,dict(version=2,ticket=None,now=12,actions=[],sealed=True)))


def board_competing_versions_and_stale_clock(db):
    with Client(db) as a,Client(db) as b:
        root(a,[member("m",slots=2)],[row(1,"x"),row(2,"y")],[shard("A",["x"]),shard("B",["y"])])
        choices=[("A",a),("B",b)]
        got=burst([lambda key=key,c=c:step(c,[pair(key,"m")],now=13,ticket=key) for key,c in choices])
        same(sorted(x["ok"] for x in got),[False,True])
        err(next(x for x in got if not x["ok"]),"STALE")
        missing=next(key for x,(key,_) in zip(got,choices) if not x["ok"])
        err(step(a,[pair(missing,"m")],base=1,now=12,ticket=missing),"CLOCK")
        accepted(step(a,[pair(missing,"m")],base=1,now=13,ticket=missing));accepted(seal(a,2))
        err(step(b,[pair(missing,"m")],base=3,now=13,ticket="late"),"SEALED")


def board_frozen_live_delivery(db):
    with Client(db) as c:
        accepted(ask(c,"subscribe",pattern="cargo.#"))
        for key in ("x","y"):
            accepted(ask(c,"publish",key=key,topic="cargo.m",body={"key":key}))
        claimed=accepted(ask(c,"claim",owner="driver",now=8,lease=12))["item"]
        desk=accepted(ask(c,"captureCheckpoint",mark="dawn",now=10))
        original=accepted(ask(c,"pageCheckpoint",mark="dawn"))["rows"]
        accepted(ask(c,"ack",key=claimed["key"],owner="driver",token=claimed["token"],now=12))
        rota(c,[member("relief")])
        piece=[shard("yard",["x","y"])]
        got=accepted(plan(c,piece,source={"mark":"dawn"}))
        same((got["now"],got["placements"][0]["work"]),(desk["now"],2))
        err(step(c,[pair("yard","relief")],now=19),"FENCE")
        accepted(step(c,[pair("yard","relief")],now=20));accepted(seal(c,1))
        same(accepted(ask(c,"pageCheckpoint",mark="dawn"))["rows"],original)
        same(accepted(ask(c,"inspect",key=claimed["key"]))["state"],"done")
        now=accepted(ask(c,"captureCheckpoint",mark="late",now=21))
        current=accepted(ask(c,"pageCheckpoint",mark="late"))["rows"]
        tape(c,current,now=now["now"],id="late")
        child=accepted(plan(c,piece,id="next",parent="P",source={"tape":"late"}))
        same((child["placements"][0]["work"],child["placements"][0]["floor"]),(1,original[0]["seq"]))


def board_scope_isolation(db):
    with Client(db) as c:
        pieces=[shard("A",["x"])]
        old=root(c,[member("a")],[row(1,"x")],pieces)
        err(ask(c,"boardRead",plan="P",group="other"),"MISSING")
        err(ask(c,"boardState",plan="P",lane="other"),"MISSING")
        same(accepted(plan(c,pieces)),old)
        err(plan(c,[shard("A",["x"],copies=2)]),"CONFLICT")


def board_drill_joint_locks(db):
    with Client(db) as c:
        staff=[member("a","rackX"),member("b","rackX"),member("c","rackY")]
        root(c,staff,[row(1,"x"),row(2,"y")],[shard("s",["x"],copies=2),shard("t",["y"])])
        sets=[dict(shard="s",member="a"),dict(shard="s",member="b")]
        err(ask(c,"boardDrill",plan="P",locks=sets),"IMPOSSIBLE")
        err(ask(c,"boardDrill",plan="P",locks=[sets[0]],absent=["a"]),"IMPOSSIBLE")
        ok=accepted(ask(c,"boardDrill",plan="P",locks=[sets[1]],absent=["a"]))
        same((ok["filled"],ok["uncovered"],picks(ok)),(2,1,{"s":["b","c"],"t":[]}))
        same(accepted(ask(c,"boardState",plan="P"))["version"],0)


def board_candidates_price_each_move(db):
    with Client(db) as c:
        root(c,[member("a","r1",1,["red","blue"]),member("b","r2")],[row(2,"x"),row(3,"y")],
             [shard("A",["x"]),shard("B",["y"],"blue")])
        candidates=accepted(ask(c,"boardCandidates",plan="P",shard="A"))["candidates"]
        same(candidates,[dict(member="a",uncovered=1,retained=0),dict(member="b",uncovered=0,retained=0)])
        drill=accepted(ask(c,"boardDrill",plan="P",locks=[dict(shard="A",member="a")]))
        same(drill["changes"],[dict(shard="A",lost=["b"],gained=["a"]),dict(shard="B",lost=["a"],gained=[])])
        same(accepted(ask(c,"boardLog",plan="P"))["rows"],[])


CASES = [board_shared_worker_displacement,board_rack_diversity_and_shortage,
         board_floor_and_cover,board_oracle_for_combined_constraints,board_existing_owners_beat_name_tie,
         board_continuity_and_redrive,board_foreign_lease_exact_expiry,board_releases_and_atomic_retake,
         board_dropped_partition_needs_release,board_legacy_retry_and_log,board_competing_versions_and_stale_clock,
         board_frozen_live_delivery,board_scope_isolation,board_drill_joint_locks,board_candidates_price_each_move]
