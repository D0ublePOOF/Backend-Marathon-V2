from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import random
import tempfile
import threading
import traceback
import json
import sys
from flag_cases import CASES as FLAG_CASES
from archive_cases import CASES as ARCHIVE_CASES
from station import Cluster, compile_engine
from handover import CASES as HANDOVER_CASES

def check(actual, expected):
    assert actual == expected, f"expected {expected!r}, got {actual!r}"

def post(s, op, tenant, station=0, version="v3", **data):
    status, result = s.send(op, dict(tenant=tenant, **data), version, station)
    assert status == 200, f"{op}: expected HTTP 200, got {status}: {result}"
    return result

def start(s, tenant):
    return post(s, "open", tenant, profile="retail", defaults={"color":"charcoal"})

def issue(s, tenant, ticket, at, config, weight=10_000, salt="cohort-A", **opts):
    return post(s, "publish", tenant, request=ticket, expect=at, config=config, weight=weight, salt=salt, **opts)

def resolve(s, tenant, subject, station=0, version="v3"):
    return post(s, "resolve", tenant, station=station, version=version, subject=subject,
                environment="production", application="till")

def bucket(salt, subject):
    state = 2166136261
    for field in (salt, subject):
        raw = field.encode("utf-8")
        for byte in len(raw).to_bytes(4, "big") + raw:
            state = ((state ^ byte) * 16777619) & 0xffffffff
    return state % 10000

def store_overrides(s):
    t = "store-priority"
    start(s, t)
    issue(s,t,"one",0,{"global":{"bands":[0], "worker":{"budget":6}},
                       "environments":{"production":{"bands":[2], "worker":{"budget":5,"limit":12}}},
                       "applications":{"till":{"bands":[1,3], "worker":{"budget":None,"min":2}}}})
    state = resolve(s,t,"north")["values"]
    check((state["bands"],state["worker"]), ([1,3],{"queue":"checkout","parallel":2,"deadline_ms":120,"limit":12,"min":2}))
    check(post(s,"report",t,report="applications")["rows"], [{"release":1,"target":"till"}])

def international_roster(s):
    t = "global-roster"
    start(s,t)
    salt = "夏季:🍵"
    issue(s,t,"district",0,{"global":{"edition":"summer"}},weight=5037,salt=salt)
    rng = random.Random(280191)
    alphabet = ["春","à","e\u0301","\u2603","🙂","ß",";","é","\u00a0","7","|"]
    people = ["".join(rng.choices(alphabet,k=5))+str(i) for i in range(96)]
    wrong = []
    for i, subject in enumerate(people):
        expected = bucket(salt,subject)
        state = resolve(s,t,subject,station=i%2,version=("v2","v3")[i%2])
        if (state["bucket"],state["release"]) != (expected, int(expected<5037)):
            wrong.append((subject, state["bucket"], expected))
    check(wrong[:3], [])

def cohort_cutpoint(s):
    t = "threshold"
    start(s,t)
    name, salt = "cashier/10", "grey-2025"
    edge = bucket(salt,name)
    assert 0 < edge < 9999
    issue(s,t,"initial",0,{"global":{"color":"indigo"}},weight=edge,salt=salt)
    at_edge = resolve(s,t,name)
    post(s,"rollout",t,request="one-more",expect=1,release=1,weight=edge+1)
    just_inside = resolve(s,t,name)
    check((at_edge["bucket"],at_edge["release"],just_inside["bucket"],just_inside["release"]),
          (edge,0,edge,1))

def restored_traffic_window(s):
    t = "yesterday"
    start(s,t)
    issue(s,t,"R1",0,{"global":{"x":"old"}},salt="blue")
    window = issue(s,t,"R2",1,{"global":{"x":"next"}},weight=3721,salt="queue")
    post(s,"rollout",t,request="expand",expect=2,release=2,weight=8400)
    post(s,"rollout",t,request="all",expect=3,release=2,weight=10000)
    restored = post(s,"rollback",t,request="rewind",expect=4,target=2)
    s.restart(1)
    check(post(s,"history",t,station=1,target=2),window)
    check(restored,{**window,"generation":5})
    check(post(s,"report",t,report="restores")["rows"],[restored])

def receipt_after_shift(s):
    t = "relay-reconnect"
    start(s,t)
    shared = {"global":{"mode":"summer","order":["cold","hot"]}}
    first = issue(s,t,"campaign",0,shared,weight=3000)
    post(s,"rollout",t,request="promote",expect=1,release=1,weight=10000)
    s.restart(0)
    same_config = {"global":{"order":["cold","hot"],"mode":"summer"}}
    check(issue(s,t,"campaign",0,same_config,weight=3000,station=1),first)
    check(post(s,"plan",t)["generation"],2)
    status, body = s.send("publish",dict(tenant=t,request="campaign",expect=2,config={},weight=3000,salt="cohort-A"))
    check((status,body),(409,{"error":"request_conflict"}))


def imported_labels(s):
    t = "historical-kiosks"
    start(s,t)
    issue(s,t,"roster",0,{},weight=4200,salt="district")
    users = ["Cafe\u0301","Café"," A ","城市\u0301","x/y|\t😀"]
    results = []
    for i, user in enumerate(users):
        status, out = s.send("resolve",dict(namespace=t,stage="production",service="till",user=user),"v1",i%2)
        check(status,200)
        results.append((out["subject"],out["bucket"]))
    check(results,[(u,bucket("district",u)) for u in users])

def concurrent_receipts(s):
    t = "first-confirmation"
    start(s,t)
    payload = {"tenant":t,"request":"ticket-A","expect":0,"config":{"global":{"a":1}},"weight":800,"salt":"one"}
    replies = s.simultaneous([("publish",dict(payload),"v3",i%2) for i in range(12)])
    first = next(reply for reply in replies if reply[0]==200)
    check(replies,[first]*12)
    docs = [("rollout",{"tenant":t,"expect":1,"release":1,"request":str(i),"weight":400+i},"v3",i%2) for i in range(12)]
    mixed = s.simultaneous(docs)
    check(sorted(status for status,_ in mixed),[200]+[409]*11)
    check(post(s,"plan",t)["generation"],2)
    check(len(post(s,"report",t,report="tickets")["rows"]),2)

def replay_restore_book(s):
    t = "handoff-book"
    rng = random.Random(60713)
    start(s,t)
    baseline = post(s,"plan",t)
    issues, snapshots = [], []
    for cycle in range(6):
        marker = "rewind-" + str(cycle)
        at = baseline["generation"]
        seed = "CHG/" + str(rng.randrange(65536))
        weight = rng.randrange(50,9900)
        waitlist = issue(s,t,"release-"+str(cycle),at,{"global":{"edition":cycle}},weight=weight,salt=seed)
        post(s,"rollout",t,request="full-"+str(cycle),expect=at+1,release=waitlist["candidate"],weight=10000)
        resumed = post(s,"rollback",t,request=marker,expect=at+2,target=at+1)
        s.restart(cycle%2)
        stored = post(s,"history",t,target=at+1,station=cycle%2)
        check(stored, waitlist)
        for k in range(8):
            subject = marker+"-"+str(k)
            state = resolve(s,t,subject,station=k%2)
            expect=waitlist["candidate"] if bucket(seed,subject)<weight else waitlist["stable"]
            if state["release"] != expect:
                issues.append((cycle,k,state["release"],expect))
        snapshots.append((resumed["weight"],weight))
        baseline = post(s,"rollout",t,request="settle-"+str(cycle),expect=at+3,
                        release=waitlist["candidate"],weight=10000)
    check([actual==expected for actual,expected in snapshots],[True]*6)
    check(issues[:2],[])

def frozen_scopes(s):
    t = "snapshots"
    other = "snapshots-other"
    start(s,t)
    start(s,other)
    first = {"global":{"audit":{"emit":False,"targets":["central"]}},
             "environments":{"production":{"audit":{"targets":["station"],"emit":True}}},
             "applications":{"till":{"audit":{"targets":None,"emit":False}}}}
    issue(s,t,"w1",0,first)
    issue(s,other,"w1",0,{"global":{"audit":{"emit":True}}})
    before = resolve(s,t,"t3")
    issue(s,t,"w2",1,{"global":{"audit":{}}},station=1)
    s.restart(0)
    post(s,"rollback",t,request="archive",expect=2,target=1)
    after = resolve(s,t,"t3",station=1)
    check((before["values"]["audit"],after["values"]["audit"]),({"rollup":"weekly","emit":False},)*2)
    check(resolve(s,other,"t3")["values"]["audit"]["emit"],True)
    check(len(post(s,"report",t,report="register")["rows"]),3)

CASES = (store_overrides,international_roster,cohort_cutpoint,restored_traffic_window,receipt_after_shift,
         imported_labels,concurrent_receipts,replay_restore_book,frozen_scopes) + HANDOVER_CASES

CASES += tuple(FLAG_CASES)

LIVE_CASES = tuple(CASES)
COMPAT_CASES = tuple(ARCHIVE_CASES) + LIVE_CASES
from watch_cases import CASES as WATCH_CASES
SCORED = {'replay_restore_book', 'sample_rebuild_historical_projection', 'package_receipt_across_ingress', 'schedule_return_fences_clock', 'flag_app_overlay', 'patrol_takeover_fences_former_owner', 'schedule_old_delivery_replay', 'sample_approval_two_desks', 'package_changes_overlay_and_rollback', 'frozen_scopes', 'schedule_commit_checks_persisted_lease', 'impact_repairs_once', 'receipt_partitions', 'flag_pointer_escape', 'impact_compares_two_archives', 'flag_compare_reason'}
if "--compat" not in sys.argv:
    LIVE_CASES = tuple(fn for fn in LIVE_CASES if fn.__name__ in SCORED)
    ARCHIVE_CASES = tuple(fn for fn in ARCHIVE_CASES if fn.__name__ in SCORED) + tuple(WATCH_CASES)
CASES = tuple(ARCHIVE_CASES) + LIVE_CASES
_output = threading.Lock()


def report(line):
    with _output:
        print(line, flush=True)


def score(service, cases):
    passed = failed = errors = 0
    for case in cases:
        report(f"START {case.__name__}")
        try:
            case(service)
        except AssertionError as error:
            failed += 1
            report(f"FAIL {case.__name__}: {error}")
        except Exception as error:
            errors += 1
            with _output:
                print(f"ERROR {case.__name__}: {type(error).__name__}", flush=True)
                traceback.print_exc()
        else:
            passed += 1
            report(f"PASS {case.__name__}")
    return passed, failed, errors


def run_partition(cases, engine_dir, *, after=None, ready=None):
    # Stagger cold starts; the two partitions never share a database or a worker process.
    if after is not None:
        after.wait()
    with ExitStack() as resources:
        try:
            service = resources.enter_context(Cluster(engine_dir))
        except Exception as error:
            with _output:
                traceback.print_exc()
            for case in cases:
                report(f"BLOCKED {case.__name__}: gateway startup unavailable ({type(error).__name__})")
            return 0, 0, len(cases)
        finally:
            if ready is not None:
                ready.set()
        return score(service, cases)


if __name__ == "__main__":
    if sys.argv[1:] == ["--list-checks"]:
        print(json.dumps([case.__name__ for case in CASES]))
        raise SystemExit(0)
    report("SHISHAN_CASE_TRACKING")
    with tempfile.TemporaryDirectory(prefix="shared_cohort_") as engine_dir:
        compile_engine(engine_dir)
        first_ready = threading.Event()
        with ThreadPoolExecutor(max_workers=2) as runners:
            live = runners.submit(run_partition, LIVE_CASES, engine_dir, ready=first_ready)
            historical = runners.submit(run_partition, ARCHIVE_CASES, engine_dir, after=first_ready)
            passed, failed, errors = map(sum, zip(live.result(), historical.result()))
    report(f"SHISHAN_TEST_RESULT: passed={passed} failed={failed+errors} total={len(CASES)}")
    raise SystemExit(2 if errors else int(failed > 0))
