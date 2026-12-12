from client import Client, accepted, same, burst

from contextlib import contextmanager

class CheckpointSession:
    def __init__(self, gateway, prefix):
        self.gateway = gateway
        self.prefix = prefix

    def call(self, op, **fields):
        # Message keys, registrations, marks and consumer state all belong to a lane.
        for field in ("lane","channel"):
            if field in fields:
                fields[field] = self.prefix + fields[field]
        return self.gateway.call(op, **fields)


@contextmanager
def connect(target):
    if isinstance(target, CheckpointSession):
        yield target
    else:
        with Client(target) as client:
            yield client


LANE, GROUP = "物流北", "夜班"
INVALID = {"ok":False,"code":"INVALID"}
MISSING = {"ok":False,"code":"MISSING"}
CONFLICT = {"ok":False,"code":"CONFLICT"}


def call(c, op, **fields):
    return c.call(op, **{"lane":LANE, "group":GROUP, **fields})


def join(c, lane=LANE, group=GROUP, pattern="cargo.*"):
    return accepted(call(c,"subscribe",lane=lane,group=group,pattern=pattern))


def send(c,key,**fields):
    return accepted(call(c,"publish",key=key,**{"topic":"cargo.one","body":{"id":key},**fields}))["seq"]


def color(c,key,due):
    return accepted(call(c,"priorityPublish",key=key,topic="cargo.red",body={"id":key},color="red",release=due))["seq"]


def take(c, now=10, owner="A", lease=5, **fields):
    row = accepted(call(c,"claim",owner=owner,now=now,lease=lease,**fields))["item"]
    assert row is not None, "Expected an assigned envelope"
    return row


def settle(c,row,op="ack",now=11,owner="A",**fields):
    return accepted(call(c,op,key=row["key"],token=row["token"],owner=owner,now=now,**fields))


def snap(c,mark="shift",now=12,**fields):
    return accepted(call(c,"captureCheckpoint",mark=mark,now=now,**fields))


def page(c,mark="shift",**fields):
    return accepted(call(c,"pageCheckpoint",mark=mark,**fields))


def listing(c,**fields):
    return accepted(call(c,"listCheckpoints",**fields))


def compare(c,before="before",after="after",**fields):
    return accepted(call(c,"compareCheckpoints",before=before,after=after,**fields))


def ack_two(c):
    join(c)
    first=send(c,"first")
    second=send(c,"second")
    first_lease,second_lease=take(c),take(c,owner="B")
    settle(c,second_lease,owner="B")
    return first,second,first_lease


def test_checkpoint_empty_group(db):
    """已订阅但无消息时可以封存第一卷。ordinal=1，last 和 floor 均为 0，五种状态计数全为 0。"""
    with connect(db) as c:
        join(c)
        r=snap(c)
        same((r["ordinal"],r["last"],r["floor"],r["counts"]),(1,0,0,dict(ready=0,leased=0,delayed=0,acked=0,dead=0)))


def test_checkpoint_unknown_group(db):
    """未在此业务线订阅的组不能封卷或列卷，两种操作都返回 MISSING。"""
    with connect(db) as c:
        join(c,group="另组")
        same(call(c,"captureCheckpoint",mark="shift",now=5),MISSING)
        same(call(c,"listCheckpoints"),MISSING)
        join(c)
        same(call(c,"readCheckpoint",mark="missing"),MISSING)
        same(call(c,"pageCheckpoint",mark="missing"),MISSING)


def test_checkpoint_new_subscription(db):
    """新增订阅只收到后续发布。旧消息的序号不能出现在新组的卷内，空卷和首个非空卷各自占一个 ordinal。"""
    with connect(db) as c:
        send(c,"older")
        join(c)
        early=snap(c,"early")
        last=send(c,"after")
        late=snap(c,"late")
        same((early["last"],early["ordinal"],late["last"],late["ordinal"]),(0,1,last,2))
        same([r["key"] for r in page(c,"late")["rows"]],["after"])


def test_checkpoint_floor_waits_for_earlier(db):
    """先确认第二条消息、第一条仍被租用时，floor 保持 0，即使 last 已指向第二条。"""
    with connect(db) as c:
        first,second,_=ack_two(c)
        r=snap(c)
        same((r["last"],r["floor"],r["counts"]["leased"],r["counts"]["acked"]),(second,0,1,1))


def test_checkpoint_floor_advances_on_gap_close(db):
    """前面缺的确认补到后，下一卷的 floor 一次越过已确认的后续消息；旧卷保持原水位。"""
    with connect(db) as c:
        first,second,lease=ack_two(c)
        snap(c,"before")
        settle(c,lease)
        after=snap(c,"after")
        prior=accepted(call(c,"readCheckpoint",mark="before"))
        same((prior["floor"],after["floor"]),(0,second))


def test_checkpoint_floor_ignores_unassigned(db):
    """全局序号里没有分给本组的投递不阻塞水位。前后两笔本组投递都已确认时，floor 等于后一笔的 seq。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        send(c,"skip",topic="other")
        last=send(c,"two")
        settle(c,take(c))
        settle(c,take(c))
        r=snap(c)
        same((r["floor"],r["last"],r["ordinal"],r["counts"]["acked"]),(last,last,1,2))


def test_checkpoint_floor_dead_blocks(db):
    """最前一条已进入死信，后面的消息即使确认，也不能把连续确认水位推过死信。"""
    with connect(db) as c:
        join(c)
        send(c,"stuck")
        for tick in (1,3,5): settle(c,take(c,now=tick),op="nack",now=tick)
        send(c,"ok")
        settle(c,take(c,now=8),now=8)
        r=snap(c)
        same((r["floor"],r["counts"]["dead"],r["counts"]["acked"]),(0,1,1))


def test_checkpoint_ordinary_ready_projection(db):
    """普通待领消息在卷内为 ready、attempt=0、generation=0，owner、until 和 due 均为 null，序号与发布回执一致。"""
    with connect(db) as c:
        join(c)
        seq=send(c,"零件")
        snap(c)
        same(page(c)["rows"],[dict(seq=seq,key="零件",state="ready",attempt=0,generation=0,owner=None,until=None,due=None)])



def test_checkpoint_lease_exact_deadline(db):
    """普通租约在 now=until 且未到次数上限时，检查点将其计为 ready，卷内不再带旧 owner 或 until。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        take(c,now=20,lease=7)
        r=snap(c,now=27)
        x=page(c)["rows"][0]
        same((r["counts"]["ready"],x["state"],x["owner"],x["until"]),(1,"ready",None,None))
        earlier=snap(c,"earlier",26)
        old=page(c,"earlier")["rows"][0]
        same((earlier["counts"]["leased"],old["owner"],old["until"],old["attempt"]),(1,"A",27,1))


def test_checkpoint_inspection_never_claims(db):
    """封卷观察到过期租约时不代为领取或回收。卷中呈 ready，持久草稿仍为 leased，直到消费者按自己的流程操作。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        take(c)
        snap(c,now=15)
        same(page(c)["rows"][0]["state"],"ready")
        same(accepted(call(c,"inspect",key="one"))["state"],"leased")
        same(take(c,now=15)["attempt"],2)


def test_checkpoint_third_expiry(db):
    """第三次租约到期时卷内视作 dead；attempt=3、原代次保留。读卷不改变现场持久状态。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        for tick in (10,20): settle(c,take(c,now=tick),op="nack",now=tick)
        take(c,now=30,lease=3)
        r=snap(c,now=33)
        x=page(c)["rows"][0]
        same((r["counts"]["dead"],x["state"],x["attempt"],x["generation"]),(1,"dead",3,0))


def test_checkpoint_color_before_release(db):
    """尚未到 release 的彩色消息计为 delayed。周转页保留 due，普通 ready 消息仍算可领。"""
    with connect(db) as c:
        join(c)
        send(c,"plain")
        color(c,"scheduled",25)
        r=snap(c,now=24)
        same((r["counts"]["ready"],r["counts"]["delayed"]),(1,1))
        same([(x["key"],x["due"]) for x in page(c,state="delayed")["rows"]],[("scheduled",25)])
        at_release=snap(c,"release",25)
        same((at_release["counts"]["ready"],at_release["counts"]["delayed"]),(2,0))
        same(page(c,state="delayed")["rows"][0]["state"],"delayed")



def test_checkpoint_color_retry_due(db):
    """彩色消息被延后重试，卷内 due 取本次重试的新到期时间；释放前后两卷分别为 delayed 和 ready。"""
    with connect(db) as c:
        join(c)
        color(c,"schedule",0)
        leases=accepted(call(c,"priorityClaim",worker="A",lease=10,count=1,now=3))["items"]
        assert len(leases)==1
        accepted(call(c,"prioritySettle",worker="A",key="schedule",receipt=leases[0]["receipt"],now=4,result="retry",delay=7))
        snap(c,"notyet",10)
        snap(c,"released",11)
        same([(page(c,k)["rows"][0]["state"],page(c,k)["rows"][0]["due"]) for k in ("notyet","released")],[("delayed",11),("ready",11)])


def test_checkpoint_generation_persists(db):
    """旧死信重投时 generation 增 1，attempt 重置为 0。封存后的死信卷仍显示旧代和三次领取。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        for t in (10,20,30): settle(c,take(c,now=t),op="nack",now=t)
        snap(c,"dead",31)
        accepted(call(c,"redrive",key="one"))
        snap(c,"next",32)
        same([(page(c,k)["rows"][0]["generation"],page(c,k)["rows"][0]["attempt"]) for k in ("dead","next")],[(0,3),(1,0)])


def test_checkpoint_isolated_group_copies(db):
    """同一消息分给两个组，各组可以用同名卷号并独立确认。先确认的组是 acked，另一组的 ready 行不带持有人或截止。"""
    with connect(db) as c:
        join(c)
        join(c,group="镜像")
        seq=send(c,"one")
        settle(c,take(c))
        snap(c)
        snap(c,group="镜像")
        same((page(c)["rows"][0]["state"],page(c,group="镜像")["rows"][0]["until"]),("acked",None))


def test_checkpoint_isolated_lanes(db):
    """不同业务线可复用组名、消息 key 和卷号。序号、内容、卷清单及游标按业务线隔离。"""
    with connect(db) as c:
        join(c)
        join(c,lane="西")
        first=send(c,"same")
        last=send(c,"same",lane="西")
        snap(c)
        snap(c,lane="西")
        same([page(c,**p)["rows"][0]["seq"] for p in ({},{"lane":"西"})],[first,last])
        same([listing(c,**p)["next"] for p in ({},{"lane":"西"})],[None,None])


def test_checkpoint_clock_replay_conflict(db):
    """相同 lane、group、mark 和时钟是同一张卷。只改 now 重发返回 CONFLICT，读回的卷时钟不变。"""
    with connect(db) as c:
        join(c)
        r=snap(c,now=4)
        same(call(c,"captureCheckpoint",mark="shift",now=5),CONFLICT)
        same(accepted(call(c,"readCheckpoint",mark="shift")),r)


def test_checkpoint_replay_excludes_future(db):
    """封卷后又有新消息。相同时钟重发原卷号仍得到最初的行集合、last 和分类计数。"""
    with connect(db) as c:
        join(c)
        first=send(c,"one")
        r=snap(c)
        send(c,"later")
        same(snap(c),r)
        same([x["seq"] for x in page(c)["rows"]],[first])


def test_checkpoint_racing_captures(db):
    """两个进程同时用同号、同刻封卷，收到同一回执，仅生成一个 ordinal，之后新卷号紧随其后。"""
    with connect(db) as c:
        join(c)
        with connect(db) as b:
            results=burst([lambda:snap(c),lambda:snap(b)])
        same(results[0],results[1])
        same((results[0]["ordinal"],snap(c,"next")["ordinal"]),(1,2))


def test_checkpoint_read_after_restart(db):
    """网关关闭并重新打开后可查原卷和页内的历史租约。即使现场已经确认，原卷仍保留当时的 owner。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        row=take(c)
        before=snap(c)
        settle(c,row)
    with connect(db) as restart:
        same(accepted(call(restart,"readCheckpoint",mark="shift")),before)
        line=page(restart)["rows"][0]
        same((line["state"],line["owner"],line["until"]),("leased","A",15))



def test_checkpoint_sort_by_sequence(db):
    """页内按投递 seq 升序，与 key 的字母或 Unicode 排序无关。恰好取完最后一项时 next 为 null。"""
    with connect(db) as c:
        join(c)
        keys=["Ω","A","北"]
        seq=[send(c,k) for k in keys]
        snap(c)
        p=page(c,limit=3)
        same(([r["key"] for r in p["rows"]],[r["seq"] for r in p["rows"]],p["next"]),(keys,seq,None))


def test_checkpoint_strict_item_cursor(db):
    """after 是排他的 seq。翻页从严格大于上一页最后序号的消息开始，没有重复，也不会跳过下一笔。"""
    with connect(db) as c:
        join(c)
        seq=[send(c,str(i)) for i in range(3)]
        snap(c)
        a=page(c,limit=1)
        b=page(c,after=a["next"],limit=2)
        same((a["next"],[x["seq"] for x in b["rows"]],b["next"]),(seq[0],seq[1:],None))
        same(page(c,after=9007199254740991),{"ok":True,"rows":[],"next":None})


def test_checkpoint_state_before_lookahead(db):
    """先按状态筛选，再判断是否有下一页。全卷有更多行、当前状态只剩最后一行时 next 为 null。"""
    with connect(db) as c:
        first,second,_=ack_two(c)
        snap(c)
        p=page(c,state="acked",limit=1)
        same(([x["seq"] for x in p["rows"]],p["next"]),([second],None))
        same(page(c,state="dead"),{"ok":True,"rows":[],"next":None})




def test_checkpoint_invalid_page_state(db):
    """状态必须是 any 或五种已登记的观察状态。将内部持久值 done 当作公开状态传入，返回 INVALID。"""
    with connect(db) as c:
        join(c)
        snap(c)
        same(call(c,"pageCheckpoint",mark="shift",state="done"),INVALID)
        same([call(c,"pageCheckpoint",mark="shift",limit=n) for n in (0,81,"1",True)],[INVALID]*4)
        same([call(c,"pageCheckpoint",mark="shift",after=n) for n in (-1,"3",2**53)],[INVALID]*3)




def test_checkpoint_legacy_page_mapping(db):
    """旧台 legacyCheckpointPage 的 since、rows、status 对应 after、limit、state。按旧台查询下一行得到与新版相同的封存序号。"""
    with connect(db) as c:
        join(c)
        ids=[send(c,str(i)) for i in range(3)]
        accepted(c.call("legacyCheckpoint",channel=LANE,station=GROUP,ticket="旧 B",time=12))
        p=accepted(c.call("legacyCheckpointPage",channel=LANE,station=GROUP,ticket="旧 B",since=ids[0],rows=1,status="ready"))
        same(p,page(c,"旧 B",after=ids[0],limit=1,state="ready"))
        same(([r["seq"] for r in p["rows"]],p["next"]),([ids[1]],ids[1]))


def test_checkpoint_mark_list_order(db):
    """卷清单依照该组首次封存的顺序排列，与卷名字典序和观察时钟大小无关。ordinal 从 1 连续增长。"""
    with connect(db) as c:
        join(c)
        for name,tick in (("Z",50),("A",10),("中",20)): snap(c,name,tick)
        r=listing(c)
        same(([(x["mark"],x["ordinal"]) for x in r["marks"]],r["next"]),([("Z",1),("A",2),("中",3)],None))
        first=listing(c,limit=2)
        tail=listing(c,after=first["next"],limit=1)
        same((first["next"],[x["mark"] for x in tail["marks"]],tail["next"]),(2,["中"],None))



def test_checkpoint_mark_list_shared_identity(db):
    """旧台和网页对同名同刻的封卷互认。即使现有卷从空队列开始，原回执和 ordinal 也一致。"""
    with connect(db) as c:
        join(c)
        legacy=accepted(c.call("legacyCheckpoint",channel=LANE,station=GROUP,ticket="N",time=10))
        same(snap(c,"N",10),legacy)
        same((legacy["ordinal"],len(listing(c)["marks"])),(1,1))


def test_checkpoint_diff_added_items(db):
    """比对两张卷时新发布的消息只在 after 一侧出现，before 为 null，追加项按 seq 升序。"""
    with connect(db) as c:
        join(c)
        snap(c,"before",10)
        seq=[send(c,k) for k in ("Z","A")]
        snap(c,"after",10)
        result=compare(c)
        same([(x["seq"],x["before"],x["after"]["key"]) for x in result["rows"]],[(seq[0],None,"Z"),(seq[1],None,"A")])


def test_checkpoint_diff_lease_acquired(db):
    """对同一投递从 ready 到 leased 的两份快照，比对项保留双方的完整行，包含新的所有者、截止和领取次数。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        snap(c,"before",9)
        take(c)
        snap(c,"after",11)
        rows=compare(c)["rows"]
        same(len(rows),1)
        same((rows[0]["before"]["until"],rows[0]["after"]["owner"],rows[0]["after"]["until"],rows[0]["after"]["attempt"]),(None,"A",15,1))


def test_checkpoint_diff_same_state_new_attempt(db):
    """两次都是 leased 的消息，重新领取改变 attempt、owner 或 until 时仍应出现在差异中。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        take(c)
        snap(c,"before",12)
        take(c,now=16,owner="B")
        snap(c,"after",17)
        rows=compare(c)["rows"]
        same(len(rows),1)
        same([(rows[0][x]["state"],rows[0][x]["attempt"]) for x in ("before","after")],[("leased",1),("leased",2)])


def test_checkpoint_diff_ignores_unchanged(db):
    """两份快照的业务时钟不同但所有账面字段相同，差异 rows 为空；同一张卷也可与自身比较。"""
    with connect(db) as c:
        join(c)
        send(c,"one")
        snap(c,"before",1)
        snap(c,"after",2)
        same(compare(c),{"ok":True,"before":"before","after":"after","rows":[]})
        same(compare(c,"before","before"),{"ok":True,"before":"before","after":"before","rows":[]})


def test_checkpoint_diff_backwards(db):
    """后卷观察时间早于前卷时，比对返回 INVALID；同一观察时间的两张不同卷可以互比。"""
    with connect(db) as c:
        join(c)
        snap(c,"first",8)
        snap(c,"older",7)
        same(call(c,"compareCheckpoints",before="first",after="older"),INVALID)
        snap(c,"equal",8)
        same(compare(c,"first","equal")["rows"],[])


def test_checkpoint_diff_missing_scope(db):
    """两张卷必须都属于指定业务线和组。另一组即使有同名目标卷，也不能替代缺失卷。"""
    with connect(db) as c:
        join(c)
        join(c,group="他组")
        snap(c,"before",1)
        snap(c,"after",2,group="他组")
        same(call(c,"compareCheckpoints",before="before",after="after"),MISSING)


def test_checkpoint_diff_frozen_after_ack(db):
    """两张快照的差异一旦封存就保持原样。之后确认、再发布及另一进程重读都不能改写历史差异。"""
    with connect(db) as c:
        join(c)
        seq=send(c,"one")
        snap(c,"before",9)
        row=take(c)
        snap(c,"after",10)
        saved=compare(c)
        settle(c,row)
        send(c,"after publication")
        with connect(db) as other: same(compare(other),saved)
        same([x["seq"] for x in saved["rows"]],[seq])


CASES = [
    test_checkpoint_empty_group,
    test_checkpoint_unknown_group,
    test_checkpoint_new_subscription,
    test_checkpoint_floor_waits_for_earlier,
    test_checkpoint_floor_advances_on_gap_close,
    test_checkpoint_floor_ignores_unassigned,
    test_checkpoint_floor_dead_blocks,
    test_checkpoint_ordinary_ready_projection,
    test_checkpoint_lease_exact_deadline,
    test_checkpoint_inspection_never_claims,
    test_checkpoint_third_expiry,
    test_checkpoint_color_before_release,
    test_checkpoint_color_retry_due,
    test_checkpoint_generation_persists,
    test_checkpoint_isolated_group_copies,
    test_checkpoint_isolated_lanes,
    test_checkpoint_clock_replay_conflict,
    test_checkpoint_replay_excludes_future,
    test_checkpoint_racing_captures,
    test_checkpoint_read_after_restart,
    test_checkpoint_sort_by_sequence,
    test_checkpoint_strict_item_cursor,
    test_checkpoint_state_before_lookahead,
    test_checkpoint_invalid_page_state,
    test_checkpoint_legacy_page_mapping,
    test_checkpoint_mark_list_order,
    test_checkpoint_mark_list_shared_identity,
    test_checkpoint_diff_added_items,
    test_checkpoint_diff_lease_acquired,
    test_checkpoint_diff_same_state_new_attempt,
    test_checkpoint_diff_ignores_unchanged,
    test_checkpoint_diff_backwards,
    test_checkpoint_diff_missing_scope,
    test_checkpoint_diff_frozen_after_ack,
]


OWN_GATEWAY = {test_checkpoint_read_after_restart, test_checkpoint_racing_captures, test_checkpoint_diff_frozen_after_ack}
