import json
import random


def witness(tenant, plan):
    ordered = [tenant, *(plan[name] for name in ("generation", "stable", "candidate", "weight", "salt"))]
    data = json.dumps(ordered, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    state = 0xcbf29ce484222325
    for byte in data:
        state = ((state ^ byte) * 0x100000001b3) & ((1 << 64) - 1)
    return f"{state:016x}"


def send(s, op, tenant, station=0, version="v3", **body):
    return s.send(op, dict(tenant=tenant, **body), version, station)


def ok(s, op, tenant, **body):
    status, reply = send(s, op, tenant, **body)
    assert status == 200, f"{op}: expected HTTP 200, got {status}, {reply}"
    return reply


def setup(s, tenant):
    ok(s, "open", tenant)
    return ok(s, "publish", tenant, request="t1", expect=0, config={"global":{"tier": "first"}},
              weight=621, salt="晨间🌤e\u0301")


def named_previous_generation(s):
    t = "历史封存-1"
    previous = setup(s, t)
    ok(s, "rollout", t, request="promote", expect=1, release=1, weight=10_000)
    reply = ok(s, "checkpoint", t, target=1, request="request-α", station=1)
    assert reply == {"target": 1, "witness": witness(t, previous)}, reply
    assert send(s, "checkpoint", t, target=2, request="request-α") == (409, {"error":"checkpoint_conflict"})
    assert send(s, "checkpoint", t, target=3, request="future") == (404, {"error":"unknown_generation"})


def legacy_handover_labels(s):
    t = "legacy-handover-labels"
    previous = setup(s, t)
    marker = " 夜班-e\u0301 "
    sealed = ok(s, "checkpoint", t, version="v2", change_id=marker, generation_id=1)
    rows = ok(s, "report", t, report="checkpoints", station=1)["rows"]
    assert rows == [{"request": marker,"target": 1,"witness": witness(t, previous),"applied_generation": None}], rows
    state = ok(s,"reconcile",t,version="v1",ticket=marker,base=1,seal=sealed["witness"],station=1)
    assert state == {**previous,"generation": 2}, state


def checkout_race(s):
    t = "夜班-交班重试"
    previous = setup(s, t)
    ok(s, "rollout", t, request="promote", expect=1, release=1, weight=10_000)
    marker = "desk-handover"
    ok(s, "checkpoint", t, target=1, request=marker)
    request = dict(tenant=t, request=marker, expect=2, witness=witness(t, previous))
    replies = s.simultaneous([("reconcile", request, "v3", i % 2) for i in range(10)])
    expected = {**previous, "generation": 3}
    assert replies == [(200, expected)] * 10, replies
    assert ok(s, "plan", t) == expected
    assert ok(s, "report", t, report="checkpoints")["rows"][0]["applied_generation"] == 3


def receipt_partitions(s):
    t = "independent-receipts"
    snapshot = setup(s, t)
    ok(s,"checkpoint",t,target=1,request="night")
    ok(s,"rollout",t,request="reconcile:night",expect=1,release=1,weight=10000)
    state = ok(s,"reconcile",t,request="night",expect=2,witness=witness(t, snapshot))
    s.restart(1)
    reply = ok(s,"rollout",t,request="reconcile:night",expect=1,release=1,weight=10000,station=1)
    assert (state["generation"],reply["generation"]) == (3,2)
    mismatch = send(s,"reconcile",t,request="night",expect=3,witness="0"*16)
    assert mismatch == (409,{"error":"checkpoint_conflict"}), mismatch
    assert ok(s,"plan",t)["generation"] == 3


def checkpoint_cache(s):
    t = "投放-交班缓存"
    previous = setup(s, t)
    ok(s,"rollout",t,request="promote",expect=1,release=1,weight=10000)
    subject = "台账·9"
    params = dict(subject=subject, environment="production", application="till")
    ok(s,"resolve",t,**params)
    token = witness(t, previous)
    ok(s,"checkpoint",t,request="checkpoint",target=1,station=1)
    ok(s,"reconcile",t,request="checkpoint",expect=2,witness=token,station=1)
    local = ok(s,"resolve",t,**params)
    s.restart(1)
    assert local == ok(s,"resolve",t,station=1,**params)
    assert local["generation"] == 3


def sampled_seals(s):
    rng = random.Random(7321)
    t = "unicode-window-密封"
    ok(s,"open",t)
    for i in range(12):
        salt = "".join(rng.choices(["λ", "中", "🍐", "e\u0301", "\t", "\n", "ʼ", "Z"], k=7))
        state = ok(s,"publish",t,request=f"P{i}",expect=i,config={},weight=10000,salt=salt)
        got = ok(s,"checkpoint",t,request=f"S{i}",target=i+1,station=i%2)
        assert got == {"target": i+1, "witness": witness(t, state)}, (i, got)


CASES = (named_previous_generation,legacy_handover_labels,checkout_race,
         receipt_partitions,checkpoint_cache,sampled_seals)
