from contextlib import ExitStack
from random import Random
from client import Client, accepted, burst, run, same

LANE = "箱站"
def subscribe(c, group="cart", pattern="cargo.#", lane=LANE):
    return accepted(c.call("subscribe", lane=lane, group=group, pattern=pattern))

def send(c, key, topic="cargo.blue", body=None, lane=LANE):
    return c.call("publish", lane=lane, key=key, topic=topic,
                  body={"invoice":[1,2]} if body is None else body)

def claim(c, who="A", now=20, group="cart", lease=5, lane=LANE):
    return accepted(c.call("claim", lane=lane, group=group, owner=who, now=now, lease=lease))["item"]

def use(c, op, item, who="A", now=20, group="cart", lane=LANE):
    return c.call(op, lane=lane, key=item["key"], owner=who, group=group, token=item["token"], now=now)

def state(c, key, group="cart", lane=LANE):
    return c.call("inspect", key=key, group=group, lane=lane)

def one(c):
    subscribe(c)
    accepted(send(c, "PK"))

def assert_item(item):
    if item is None:
        raise AssertionError("expected a claimable delivery; received an empty handoff")
    return item

def route_matrix(db):
    rng = Random(231116)
    with Client(db) as c:
        subscribe(c, "dock", "cargo.*")
        subscribe(c, "dock", "cargo.blue")
        subscribe(c, "zones", "cargo.#")
        expected, actual = [], []
        topics = ["cargo","cargo.blue","cargo.blue.extra","other.dock"]
        topics += ["cargo." + ".".join(rng.choice(["red","green","north"]) for _ in range(rng.randint(1,4)))
                   for _ in range(24)]
        for n, topic in enumerate(topics):
            key = str(n)
            accepted(send(c, key, topic))
            actual.append((state(c,key,"dock")["ok"], state(c,key,"zones")["ok"]))
            parts = topic.split(".")
            expected.append((parts[0]=="cargo" and len(parts)==2, parts[0]=="cargo"))
        same(actual, expected)
        counts = accepted(c.call("report", lane=LANE, name="fanout"))["rows"]
        same([x["copies"] for x in counts], [a+b for a,b in expected])

def lineprinter_reissues_envelope(db):
    body = {"outer":{"codec":"gbk","nested":[{"z":7,"a":"货"}]},"zero":0}
    newer = {"zero":0,"outer":{"nested":[{"a":"货","z":7}],"codec":"gbk"}}
    with Client(db) as c:
        subscribe(c)
        result = accepted(c.call("legacySend", channel=LANE, ticket="UC",
                                 subject="cargo.blue", document=body))
    with Client(db) as resumed:
        same(send(resumed, "UC", body=newer), result)
        same(send(resumed, "UC", body={"zero":0}), {"ok":False,"code":"CONFLICT"})
        same(send(resumed, "UC", topic="cargo.red", body=newer), {"ok":False,"code":"CONFLICT"})
        item = assert_item(claim(resumed))
        same(item["body"], body)
        accepted(use(resumed, "ack", item))
        same(claim(resumed), None)

def confirmed_subscription_visible_to_writer(db):
    with Client(db) as writer, Client(db) as registrar:
        subscribe(registrar, "early")
        accepted(send(writer, "prev"))
        subscribe(registrar, "late")
        same(state(writer, "prev", "late"), {"ok":False, "code":"MISSING"})
        accepted(send(writer, "next"))
        same(state(registrar, "next", "late")["state"], "ready")
        same(state(registrar, "next", "early")["state"], "ready")

def change_shift_exactly_at_boundary(db):
    with Client(db) as c:
        one(c)
        first = assert_item(claim(c, now=9, lease=7))
        same(claim(c, "B", now=15), None)
    with Client(db) as reopened:
        same(use(reopened,"ack",first,now=16), {"ok":False,"code":"STALE"})
        second = assert_item(claim(reopened, "B", now=16))
        same(second["attempt"], 2)
        accepted(use(reopened, "ack", second, "B", now=16))
        accepted(use(reopened, "ack", second, "B", now=60))

def same_driver_gets_a_new_claim(db):
    with Client(db) as c:
        subscribe(c, "copy")
        one(c)
        a = assert_item(claim(c))
        mirror = assert_item(claim(c, group="copy"))
        accepted(use(c, "nack", a))
        b = assert_item(claim(c))
        same(use(c, "ack", a), {"ok":False, "code":"STALE"})
        same(use(c, "ack", a, group="copy"), {"ok":False, "code":"STALE"})
        accepted(use(c, "ack", mirror, group="copy"))
        accepted(use(c, "ack", b))
        same(claim(c), None)

def dead_letter_redrive_one_group(db):
    with Client(db) as setup:
        subscribe(setup, "other")
        one(setup)
    original = []
    for n in range(3):
        with Client(db) as c:
            item = assert_item(claim(c, now=10+n))
            original.append(item)
            same(item["attempt"], n+1)
            accepted(use(c, "nack", item, now=10+n))
    with Client(db) as operator:
        same(state(operator, "PK")["state"], "dead")
        accepted(operator.call("redrive", lane=LANE, group="cart", key="PK"))
        same(state(operator, "PK", "other")["attempt"], 0)
    with Client(db) as service:
        next_item = assert_item(claim(service))
        same(next_item["attempt"], 1)
        for former in original:
            same(use(service, "ack", former), {"ok":False,"code":"STALE"})
        accepted(use(service, "ack", next_item))

def six_terminals_compete_for_one_lease(db):
    with ExitStack() as stack:
        clients = [stack.enter_context(Client(db)) for _ in range(6)]
        one(clients[0])
        for c in clients:
            accepted(c.call("health"))
        first = burst([lambda c=c, i=i: claim(c, str(i), now=100, lease=5)
                       for i,c in enumerate(clients)])
        same(sum(x is not None for x in first), 1)
        again = burst([lambda c=c, i=i: claim(c, str(i), now=105, lease=5)
                       for i,c in enumerate(clients)])
        same(sum(x is not None for x in again), 1)
        i = next(i for i,x in enumerate(again) if x is not None)
        same(again[i]["attempt"], 2)
        accepted(use(clients[i], "ack", again[i], str(i), now=105))

def independent_lanes_and_resume(db):
    with Client(db) as c:
        subscribe(c, lane="east")
        subscribe(c, lane="west")
        for lane in ("east","west"):
            accepted(send(c,"first", lane=lane))
            accepted(send(c,"second", lane=lane))
            a = assert_item(claim(c,"handover",now=40, lane=lane))
            b = assert_item(claim(c,"day",now=40, lane=lane))
            same([a["key"],b["key"]], ["first","second"])
            accepted(use(c,"ack",b,"day",now=40,lane=lane))
    for lane in ("east","west"):
        with Client(db) as reopened:
            a = assert_item(claim(reopened,"night",now=45,lane=lane))
            same([a["key"],a["attempt"]], ["first",2])
            accepted(use(reopened,"ack",a,"night",now=45,lane=lane))

def concurrent_duplicate_publications(db):
    values = [{"shipment":{"region":"west","seq":75},"priority":0},
              {"priority":0,"shipment":{"seq":75,"region":"west"}}]
    with ExitStack() as stack:
        clients = [stack.enter_context(Client(db)) for _ in range(6)]
        subscribe(clients[0])
        for c in clients: accepted(c.call("health"))
        replies = burst([lambda c=c, i=i: send(c,"same",body=values[i%2]) for i,c in enumerate(clients)])
        same([r["ok"] for r in replies], [True]*6)
        same(len({r["seq"] for r in replies}), 1)
        accepted(use(clients[0],"ack",assert_item(claim(clients[0]))))
        same(claim(clients[-1]), None)

def shift_report_reflects_new_generation_and_lane(db):
    with Client(db) as c:
        subscribe(c, "close", lane="east")
        subscribe(c, "close", lane="west")
        for lane in ("east", "west"):
            accepted(send(c, "crossing", lane=lane))
        for now in (1, 2, 3):
            item = assert_item(claim(c, "close", now, group="close", lane="east"))
            accepted(use(c, "nack", item, "close", now, group="close", lane="east"))
        same(state(c, "crossing", "close", "east")["state"], "dead")
        same(state(c, "crossing", "close", "west")["state"], "ready")
        accepted(c.call("redrive", lane="east", group="close", key="crossing"))
        renewed = assert_item(claim(c, "close", 14, group="close", lane="east"))
        same(renewed["attempt"], 1)
        same(use(c, "ack", item, "close", 14, group="close", lane="east"),
             {"ok":False, "code":"STALE"})
        accepted(use(c, "ack", renewed, "close", 14, group="close", lane="east"))
        east = accepted(c.call("report", lane="east", name="completed"))["rows"]
        west = accepted(c.call("report", lane="west", name="completed"))["rows"]
        same([row["key"] for row in east], ["crossing"])
        same(west, [])

def atomic_batch_rolls_back_after_a_late_rejection(db):
    with Client(db) as first, Client(db) as second:
        subscribe(first)
        accepted(send(first, "a"))
        accepted(send(first, "b"))
        a, b = assert_item(claim(first)), assert_item(claim(first))
        batch = {"lane": LANE, "group":"cart", "batch":"morning", "owner":"A", "now":22}
        rows = [{"key":"a", "token":a["token"], "op":"ack"},
                {"key":"b", "token":"bad receipt", "op":"nack"}]
        same(first.call("settleBatch", **batch, entries=rows), {"ok":False, "code":"STALE"})
        for key in ("a", "b"):
            same(accepted(state(second, key))["state"], "leased")
        rows[1]["token"] = b["token"]
        original = accepted(second.call("settleBatch", **batch, entries=rows))
        same(original["items"], ["a", "b"])
    with Client(db) as after_restart:
        same(after_restart.call("settleBatch", **batch, entries=rows[::-1]), original)
        rows[1]["op"] = "ack"
        same(after_restart.call("settleBatch", **batch, entries=rows), {"ok":False, "code":"CONFLICT"})

def legacy_sheet_and_current_batch_share_the_same_receipts(db):
    with Client(db) as legacy, Client(db) as modern:
        subscribe(legacy)
        for key in ("é", "north"):
            accepted(send(modern, key))
        first, second = assert_item(claim(legacy)), assert_item(claim(legacy))
        old_entries = [{"column":item["key"], "receipt":item["token"], "result":"ok"}
                       for item in (first, second)]
        settled = accepted(legacy.call("shiftReturn", channel=LANE, station="cart", ticket="board",
                                       driver="A", time=22, entries=old_entries))
        same(settled["items"], ["north", "é"])
        new_entries = [{"key":item["key"], "token":item["token"], "op":"ack"}
                       for item in (second, first)]
        same(modern.call("settleBatch", lane=LANE, group="cart", batch="board", owner="A", now=22,
                         entries=new_entries), settled)

def expired_sweep_snapshot_cannot_clear_a_reclaimed_message(db):
    with Client(db) as deliveries, Client(db) as audits:
        subscribe(deliveries)
        accepted(send(deliveries, "reclaimed"))
        accepted(send(deliveries, "abandoned"))
        for key in ("reclaimed", "abandoned"):
            same(assert_item(claim(deliveries, now=20))["key"], key)
        first_plan = accepted(audits.call("sweepPlan", lane=LANE, group="cart", now=26))["entries"]
        same([row["key"] for row in first_plan], ["reclaimed", "abandoned"])
        lease = assert_item(claim(deliveries, who="new-shift", now=26, lease=20))
        same(lease["key"], "reclaimed")
        changed = accepted(audits.call("sweepCommit", lane=LANE, group="cart", now=28, entries=first_plan))
        same(changed["changed"], ["abandoned"])
        same(accepted(state(audits, "abandoned"))["state"], "ready")
        accepted(use(deliveries, "ack", lease, "new-shift", 30))

def sweeper_respects_deadline_and_attempt_limit(db):
    with Client(db) as courier, Client(db) as audit:
        one(courier)
        for tick in (10, 11):
            lease = assert_item(claim(courier, now=tick, lease=6))
            accepted(use(courier, "nack", lease, now=tick))
        last = assert_item(claim(courier, now=12, lease=6))
        plan = accepted(audit.call("sweepPlan", lane=LANE, group="cart", now=18))["entries"]
        same(len(plan), 1)
        same(accepted(audit.call("sweepCommit", lane=LANE, group="cart", now=17, entries=plan))["changed"], [])
        same(accepted(audit.call("sweepCommit", lane=LANE, group="cart", now=18, entries=plan))["changed"], ["PK"])
        same(accepted(state(audit, "PK"))["state"], "dead")
        accepted(courier.call("redrive", lane=LANE, group="cart", key="PK"))
        revived = assert_item(claim(courier, now=18, lease=6))
        same([revived["attempt"], accepted(state(audit, "PK"))["generation"]], [1, 1])
        same(use(courier, "ack", last, now=19), {"ok":False, "code":"STALE"})

def incompatible_nested_payload_never_reaches_delivery_queue(db):
    with Client(db) as a, Client(db) as b:
        subscribe(a)
        snapshot = {"vehicle": {"checkpoints":["舟", 1.25]}}
        same(send(b, "decimal", body=snapshot), {"ok":False, "code":"INVALID"})
        same(send(a, "bignum", body={"slot":9007199254740993}), {"ok":False,"code":"INVALID"})
        same(send(a, "unicode", body={"payload":"bad\ud800"}), {"ok":False,"code":"INVALID"})
        snapshot["vehicle"]["checkpoints"][1] = 9007199254740991
        accepted(send(b, "decimal", body=snapshot))
        lease = assert_item(claim(a))
        same((lease["key"], lease["body"]), ("decimal", snapshot))
        accepted(use(b, "ack", lease))
        same(claim(a), None)

def colored(c, key, color="green", release=10, lane=LANE):
    return c.call("priorityPublish", lane=lane, key=key, topic="cargo.crate", body={"key":key}, color=color, release=release)


def colored_take(c, now, count=12, worker="day", group="cart", lane=LANE, lease=5):
    return accepted(c.call("priorityClaim", lane=lane, group=group, worker=worker, now=now, lease=lease, count=count))["items"]


def colored_done(c, item, now, result="delivered", delay=0, worker="day", group="cart", lane=LANE):
    return c.call("prioritySettle", lane=lane, group=group, key=item["key"], worker=worker,
                  receipt=item["receipt"], now=now, result=result, delay=delay)


def colored_state(c, key, group="cart", lane=LANE):
    return accepted(c.call("priorityInspect", lane=lane, group=group, key=key))


def test_colored_batch_honors_legacy_identity_and_persisted_weight_cycle(db):
    with Client(db) as sender, Client(db) as observer:
        subscribe(observer)
        accepted(send(sender, "unclassified", "cargo.crate"))
        posted = accepted(sender.call("priorityTape", channel=LANE, ticket="yellow", subject="cargo.crate",
                                      document={"key":"yellow"}, flag="Y", notBefore="0010"))
        same(colored(observer, "yellow", "amber"), posted)
        same(colored(observer, "yellow", "green"), {"ok":False,"code":"CONFLICT"})
        same(colored(observer, "yellow", "amber", 11), {"ok":False,"code":"CONFLICT"})
        same(send(observer, "yellow", "cargo.crate", {"key":"yellow"}), {"ok":False,"code":"CONFLICT"})
        same(sender.call("priorityTape", channel=LANE, ticket="invalid", subject="cargo.crate",
                         document={}, flag="R", notBefore="1e1"), {"ok":False,"code":"INVALID"})
        for key in ("R1","R2","R3","R4"):
            accepted(colored(sender, key, "red"))
        accepted(colored(sender, "G1", "green"))
        accepted(colored(sender, "G2", "green", 35))
        ordinary = assert_item(claim(observer, now=10))
        same(ordinary["key"], "unclassified")
        same(claim(observer, "elsewhere", now=10), None)
        first = colored_take(sender, 10, count=2)
        same([row["key"] for row in first], ["R1","R2"])
    with Client(db) as resumed:
        rest = colored_take(resumed, 14)
        same([row["key"] for row in rest], ["yellow","G1","R3","R4"])
        for item in rest:
            accepted(colored_done(resumed, item, 14))
        same(colored_take(resumed, 34, worker="last", count=12)[0]["key"], "R1")
        almost = colored_take(resumed, 35, worker="last", count=1)
        same([row["key"] for row in almost], ["G2"])


def test_colored_delivery_expiry_retry_redrive_and_group_isolation(db):
    with Client(db) as a, Client(db) as b:
        subscribe(a)
        subscribe(a, "backup")
        accepted(colored(b, "shared", "red", 10))
        first, = colored_take(a, 10)
        mirror, = colored_take(a, 10, group="backup")
        same(colored_done(b, first, 15), {"ok":False,"code":"STALE"})
        second, = colored_take(b, 15)
        same(second["attempt"], 2)
        same(colored_done(a, first, 16), {"ok":False,"code":"STALE"})
        same(colored_done(a, second, 16, worker="night"), {"ok":False,"code":"STALE"})
        reply = accepted(colored_done(a, second, 16, "retry", 8))
        same(reply, {"ok":True,"state":"ready","due":24})
        same(colored_done(b, second, 18, "retry", 8), reply)
        same(colored_done(b, second, 18, "retry", 9), {"ok":False,"code":"CONFLICT"})
        same(colored_take(a, 23), [])
        third, = colored_take(a, 24, lease=3)
        same(third["attempt"], 3)
        same(colored_take(b, 27), [])
        same(colored_state(a,"shared")["state"], "dead")
        same(colored_state(a,"shared","backup")["state"], "leased")
        fields = {"lane":LANE,"key":"shared","group":"cart","now":31}
        accepted(a.call("priorityRedrive", generation=0, **fields))
        same(b.call("priorityRedrive", generation=0, **fields), {"ok":False,"code":"STALE"})
        same(colored_take(a, 30), [])
        next_item, = colored_take(a, 31)
        same((next_item["generation"], next_item["attempt"]), (1,1))
        same(colored_done(b, second, 32, "retry", 8), {"ok":False,"code":"STALE"})
        same(colored_done(b, mirror, 32, group="backup"), {"ok":False,"code":"STALE"})
        accepted(colored_done(a, next_item, 32))
        records=accepted(b.call("priorityEvents",lane=LANE,group="cart",key="shared",after=0,count=20))["rows"]
        same([r["kind"] for r in records], ["claimed","claimed","deferred","claimed","expired","redriven","claimed","settled"])
        same((records[5]["generation"],records[5]["attempt"],records[5]["worker"]),(1,0,None))


def test_dispatch_policy_is_versioned_and_parallel_workers_share_weighted_cursor(db):
    with Client(db) as coordinator, Client(db) as a, Client(db) as b:
        subscribe(coordinator)
        group = {"lane":LANE,"group":"cart"}
        custom = ["green","amber","red","amber"]
        barrier_calls = [lambda c=c, s=s: c.call("priorityConfigure", edition=0, schedule=s, **group)
                         for c,s in [(a,custom),(b,["amber","red","green"])]]
        outcomes = burst(barrier_calls)
        same(sum(reply["ok"] for reply in outcomes), 1)
        same(next(reply for reply in outcomes if not reply["ok"]), {"ok":False,"code":"POLICY_MOVED"})
        actual = accepted(a.call("priorityPolicy", **group))
        same(actual, next(reply for reply in outcomes if reply["ok"]))
        schedule = actual["schedule"]
        for i in range(3):
            for hue in custom[:3]:
                accepted(colored(coordinator, f"{hue}/{i}", hue))
        completed = burst([lambda: colored_take(a, 10, count=1, worker="A"),
                           lambda: colored_take(b, 10, count=2, worker="B")])
        same(sorted(item["color"] for batch in completed for item in batch), sorted(schedule[:3]))
        same(len({item["key"] for batch in completed for item in batch}), 3)
        same(coordinator.call("priorityConfigure", edition=0, schedule=schedule, **group), actual)
    with Client(db) as reopened:
        recent, = colored_take(reopened, 10, count=1)
        same(recent["color"], schedule[3 % len(schedule)])
        same(accepted(reopened.call("priorityPolicy", lane=LANE, group="other")),
             {"ok":True,"edition":0,"schedule":["red","red","amber","green"]})

def lease_fields(item, worker="day", now=11, version=0, operation="vouchers-42"):
    return {"lane":LANE,"group":"cart","key":item["key"],"receipt":item["receipt"],
            "worker":worker,"now":now,"version":version,"operation":operation}



def shift_form(c):
    subscribe(c)
    for key in ("east","west"):
        accepted(colored(c,key,"red"))
    first,second=colored_take(c,10,count=2,lease=20)
    entries=[{"key":first["key"],"receipt":first["receipt"],"version":0,"action":"renew","lease":40},
             {"key":second["key"],"receipt":second["receipt"],"version":0,"action":"offer","recipient":"night","window":4}]
    form=dict(lane=LANE,group="cart",worker="day",now=11,operation="sheet-00")
    return entries,form


def priority_invitation_controls_the_renewed_receipt(db):
    """当班司机发出邀请，只能由获邀者在窗口内受理。缩短原邀约或冒名受理被拒；获邀者成功后旧票失效，领取次数不增加。"""
    with Client(db) as a, Client(db) as b:
        subscribe(a)
        accepted(colored(a,"transfer","amber"))
        first,=colored_take(a,10,lease=20)
        ticket=lease_fields(first,operation="invitation")
        offer=accepted(a.call("priorityOffer",**ticket,recipient="night",window=4))
        same(offer["offer"],{"recipient":"night","deadline":15})
        same(b.call("priorityOffer",**{**ticket,"operation":"short","now":12,"version":1},
                    recipient="night",window=2),{"ok":False,"code":"WINDOW"})
        action=lease_fields(offer,worker="night",now=12,version=1,operation="take")
        same(b.call("priorityAccept",**{**action,"worker":"spare"},lease=10),{"ok":False,"code":"OFFER"})
        current=accepted(b.call("priorityAccept",**action,lease=10))
        same((current["attempt"],current["until"],current["version"]),(1,30,2))
        same(a.call("priorityAccept",**action,lease=10),current)
        same(colored_done(a,first,13),{"ok":False,"code":"STALE"})


def legacy_renew_reprints_one_audit_entry_after_restart(db):
    """旧手持端补零字段续期后重启，新站按同号重放仍取原回执。期限和审计只增加一次，早先纸票不能签收。"""
    with Client(db) as a:
        subscribe(a)
        accepted(colored(a,"leg","green"))
        first,=colored_take(a,10,lease=20)
        old={"channel":LANE,"station":"cart","package":"leg","driver":"day","voucher":first["receipt"],
             "time":"0013","serial":"00","ticket":"extend","window":"040"}
        changed=accepted(a.call("priorityRenewTape",**old))
        same((changed["until"],changed["attempt"],changed["version"]),(53,1,1))
    with Client(db) as b:
        current=lease_fields(first,now=13,version=0,operation="extend")
        same(b.call("priorityRenew",**current,lease=40),changed)
        same(b.call("priorityRenewTape",**{**old,"time":"13.0"}),{"ok":False,"code":"INVALID"})
        same(colored_done(b,first,14),{"ok":False,"code":"STALE"})
        entries=accepted(b.call("priorityAudit",lane=LANE,group="cart",key="leg",after=0,count=5))
        same([(r["kind"],r["detail"]["additionalMillis"]) for r in entries["rows"]],[("renewed",23)])
        same(entries["next"],None)


def expired_invite_can_be_cancelled_without_moving_the_parcel(db):
    """邀请的截止毫秒已到，即使被邀请的人带着原票也不能接手。原持有人撤回成功，审计留下原邀请截止，运单仍归原司机。"""
    with Client(db) as c:
        subscribe(c)
        accepted(colored(c,"offer"))
        first,=colored_take(c,10,lease=12)
        offered=accepted(c.call("priorityOffer",**lease_fields(first),recipient="next",window=2))
        same(c.call("priorityAccept",**lease_fields(offered,worker="next",now=13,version=1,operation="late"),lease=5),
             {"ok":False,"code":"OFFER"})
        cancelled=accepted(c.call("priorityCancelOffer",**lease_fields(offered,now=14,version=1,operation="retract")))
        same((cancelled["version"],cancelled["offer"]),(2,None))
        rows=accepted(c.call("priorityAudit",lane=LANE,group="cart",key="offer",after=0,count=6))["rows"]
        same((rows[-1]["kind"],rows[-1]["detail"]["previousOfferDeadline"]),("withdrawn",13))
        same(accepted(c.call("priorityLeaseInfo",lane=LANE,group="cart",key="offer"))["worker"],"day")


def competing_renewals_fence_late_workers(db):
    """两个柜台同时按同一版本续租，只有一个成功。新租约到点由另一司机重新领，先前获胜的续租票不能再发起换手，代内领取次数增加一次。"""
    with Client(db) as a, Client(db) as b:
        subscribe(a)
        accepted(colored(a,"compete"))
        first,=colored_take(a,10,lease=8)
        calls=[lambda c=c,n=n: c.call("priorityRenew",**lease_fields(first,now=17,operation=n),lease=10)
               for c,n in ((a,"first"),(b,"second"))]
        answers=burst(calls)
        same(sum(row["ok"] for row in answers),1)
        same(next(row for row in answers if not row["ok"]),{"ok":False,"code":"STALE"})
        winner=next(row for row in answers if row["ok"])
        restarted,=colored_take(b,27,worker="night")
        same((restarted["attempt"],winner["until"]),(2,27))
        same(a.call("priorityOffer",**lease_fields(winner,now=27,version=1,operation="late"),recipient="other",window=1),
             {"ok":False,"code":"STALE"})
        status=accepted(a.call("priorityLeaseInfo",lane=LANE,group="cart",key="compete"))
        same((status["version"],status["offer"],status["worker"]),(0,None,"night"))


def parallel_capacity_is_local_and_does_not_seize_existing_leases(db):
    """红道限额一、黄道限额零，两站同时领取也不能超发。另一组仍按自己的限额领取；下调限额不夺走旧租约，重新开放时才发下一件。"""
    with Client(db) as a, Client(db) as b:
        subscribe(a)
        subscribe(a,"mirror")
        scope={"lane":LANE,"group":"cart"}
        limits={"red":1,"amber":0,"green":2}
        gate=accepted(a.call("prioritySetGate",**scope,edition=0,limits=limits))
        same(b.call("prioritySetGate",**scope,edition=0,limits=limits),gate)
        same(b.call("prioritySetGate",**scope,edition=0,limits={**limits,"red":2}),{"ok":False,"code":"POLICY_MOVED"})
        for key,color,release in (("r1","red",10),("r2","red",10),("y","amber",10),("g","green",20)):
            accepted(colored(a,key,color,release))
        allocations=burst([lambda c=c: colored_take(c,10,count=3) for c in (a,b)])
        active=[row for batch in allocations for row in batch]
        same([row["key"] for row in active],["r1"])
        same([row["key"] for row in colored_take(b,10,group="mirror")],["r1","r2","y"])
        load=accepted(b.call("priorityLoad",**scope,now=10))["colors"]
        same(load["red"],{"waiting":1,"delayed":0,"active":1,"limit":1,"slots":0})
        same((load["green"]["delayed"],load["amber"]["limit"]),(1,0))
        accepted(b.call("prioritySetGate",**scope,edition=1,limits={**limits,"red":0}))
        accepted(colored_done(b,active[0],11))
        same(colored_take(a,11),[])
        accepted(a.call("prioritySetGate",**scope,edition=2,limits=limits))
        same([row["key"] for row in colored_take(b,11)],["r2"])


def lifecycle_event_page_skips_replayed_deferrals(db):
    """司机退回任务并推迟 40 毫秒，换站重发同一退回。事件日志逐页只出现领取和首次退回，保留原工作人及放行时间，另一组没有这次操作。"""
    with Client(db) as a, Client(db) as b:
        subscribe(a)
        subscribe(a,"mirror")
        accepted(colored(a,"return","red"))
        first,=colored_take(a,10)
        accepted(colored_done(a,first,12,"retry",40))
        accepted(colored_done(b,first,13,"retry",40))
        scope={"lane":LANE,"group":"cart","key":"return"}
        first_page=accepted(a.call("priorityEvents",**scope,after=0,count=1))
        same([r["kind"] for r in first_page["rows"]],["claimed"])
        tail=accepted(b.call("priorityEvents",**scope,after=first_page["next"],count=2))
        same([(r["kind"],r["due"],r["worker"]) for r in tail["rows"]],[("deferred",52,"day")])
        same(tail["next"],None)
        same(accepted(a.call("priorityEvents",**{**scope,"group":"mirror"},after=0,count=5))["rows"],[])


def shift_batch_late_rejection_rolls_back_and_allows_correction(db):
    """同一张换班单后行回执错误，前行续期和审计都不落账。重复行、早于领取的表头时间也拒绝，纠正同单号后一次生效。"""
    with Client(db) as a, Client(db) as b:
        entries,form=shift_form(a)
        wrong=[entries[0],{**entries[1],"receipt":"wrong"}]
        same(b.call("priorityShiftBatch",**form,entries=wrong),{"ok":False,"code":"STALE"})
        audit={"lane":LANE,"group":"cart","after":0,"count":10}
        same(accepted(a.call("priorityAudit",**audit))["rows"],[])
        info=accepted(a.call("priorityLeaseInfo",lane=LANE,group="cart",key="east"))
        same((info["until"],info["version"]),(30,0))
        same(b.call("priorityShiftBatch",**{**form,"now":9},entries=entries),{"ok":False,"code":"STALE"})
        same(b.call("priorityShiftBatch",**form,entries=[entries[0],entries[0]]),{"ok":False,"code":"INVALID"})
        fixed=accepted(b.call("priorityShiftBatch",**form,entries=entries))
        same([row["until"] for row in fixed["items"]],[51,30])


def shift_batch_replay_after_restart_preserves_first_row_order(db):
    """批量交接只采表头的组和持有人，明细里混入的身份不改审签。重启后换序重投仍给首次顺序和首次审计，删行重投才报冲突。"""
    with Client(db) as first:
        entries,form=shift_form(first)
        entries[0].update({"group":"mirror","worker":"spare","now":23})
        saved=accepted(first.call("priorityShiftBatch",**form,entries=entries))
        same([row["key"] for row in saved["items"]],["east","west"])
    with Client(db) as reopened:
        same(reopened.call("priorityShiftBatch",**form,entries=entries[::-1]),saved)
        same(reopened.call("priorityShiftBatch",**form,entries=entries[:1]),{"ok":False,"code":"CONFLICT"})
        rows=accepted(reopened.call("priorityAudit",lane=LANE,group="cart",after=0,count=10))["rows"]
        same([(row["kind"],row["now"],row["detail"]["sheet"]) for row in rows],
             [("renewed",11,"sheet-00"),("offered",11,"sheet-00")])


from checkpoint_cases import CASES as additional_cases

COMPAT_CASES = [
    route_matrix,
    lineprinter_reissues_envelope,
    confirmed_subscription_visible_to_writer,
    change_shift_exactly_at_boundary,
    same_driver_gets_a_new_claim,
    dead_letter_redrive_one_group,
    six_terminals_compete_for_one_lease,
    independent_lanes_and_resume,
    concurrent_duplicate_publications,
    shift_report_reflects_new_generation_and_lane,
    atomic_batch_rolls_back_after_a_late_rejection,
    legacy_sheet_and_current_batch_share_the_same_receipts,
    expired_sweep_snapshot_cannot_clear_a_reclaimed_message,
    sweeper_respects_deadline_and_attempt_limit,
    incompatible_nested_payload_never_reaches_delivery_queue,
    test_colored_batch_honors_legacy_identity_and_persisted_weight_cycle,
    test_colored_delivery_expiry_retry_redrive_and_group_isolation,
    test_dispatch_policy_is_versioned_and_parallel_workers_share_weighted_cursor,
    priority_invitation_controls_the_renewed_receipt,
    legacy_renew_reprints_one_audit_entry_after_restart,
    expired_invite_can_be_cancelled_without_moving_the_parcel,
    competing_renewals_fence_late_workers,
    parallel_capacity_is_local_and_does_not_seize_existing_leases,
    lifecycle_event_page_skips_replayed_deferrals,
    shift_batch_late_rejection_rolls_back_and_allows_correction,
    shift_batch_replay_after_restart_preserves_first_row_order,
] + additional_cases


from relief_cases import CASES as relief_cases, board_receiving_archive
from yard_strip_case import board_station_strip_handover
from checkpoint_cases import test_checkpoint_floor_dead_blocks
BASE = [route_matrix, lineprinter_reissues_envelope, six_terminals_compete_for_one_lease,
        atomic_batch_rolls_back_after_a_late_rejection, expired_sweep_snapshot_cannot_clear_a_reclaimed_message,
        test_dispatch_policy_is_versioned_and_parallel_workers_share_weighted_cursor,
        priority_invitation_controls_the_renewed_receipt, shift_batch_late_rejection_rolls_back_and_allows_correction]
CASES = BASE + [test_checkpoint_floor_dead_blocks] + relief_cases + [board_station_strip_handover]


if __name__ == "__main__":
    import json, sys
    if sys.argv[1:] == ["--list-checks"]:
        print(json.dumps([case.__name__ for case in CASES]))
    else:
        from checkpoint_cases import test_checkpoint_racing_captures
        contention = (
            six_terminals_compete_for_one_lease,
            concurrent_duplicate_publications,
            test_dispatch_policy_is_versioned_and_parallel_workers_share_weighted_cursor,
            competing_renewals_fence_late_workers,
            parallel_capacity_is_local_and_does_not_seize_existing_leases,
            test_checkpoint_racing_captures,
        )
        if sys.argv[1:] == ["--compat"]:
            raise SystemExit(run(COMPAT_CASES + [board_receiving_archive], additional_cases, contention))
        raise SystemExit(run(CASES, [test_checkpoint_floor_dead_blocks],
                             [case for case in contention if case in CASES]))
