from datetime import datetime, timedelta, timezone
from race import burst

BASE = datetime(2025, 2, 1, tzinfo=timezone.utc)


def at(delta=0):
    return (BASE + timedelta(seconds=delta)).isoformat().replace("+00:00", "Z")


def notice(api, ref="A", topic="new", tenant="west", due=None):
    return api("/outbox/notice", dict(tenant=tenant, ref=ref, topic=topic, at=due or at()))


def tick(api, seconds):
    return api("/outbox/tick", {"at": at(seconds)})[1]["dispatched"]


def view(api, ident):
    return api(f"/outbox/job?id={ident}")[1]


def test_old_receipt_streams(depot):
    api, _, sink = depot
    a = notice(api)[1]
    b = api("/v1/envelope", dict(account="west", serial="A", kind="close", when=at()))
    assert b[0] == 201 and b[1]["id"] != a["id"]
    assert notice(api, topic="close")[0] == 200
    assert tick(api, 0) == 2
    assert {x["topic"] for x in sink} == {"new", "close"}


def test_receiver_disconnects_then_recovers(depot):
    api, scripts, sink = depot
    scripts["line"] = [None, None, 200]
    aid = notice(api, ref="line")[1]["id"]
    assert [tick(api, n) for n in [0, 5, 16, 20]] == [1, 1, 0, 1]
    reply = view(api, aid)
    assert reply["state"] == "delivered"
    assert [x["status"] for x in reply["attempts"]] == [503, 503, 200]
    assert [x["attempt"] for x in sink] == [1, 2, 3]


def dead(depot, ref="packet", tenant="west"):
    api, scripts, _ = depot
    scripts[ref] = [304]
    code, row = notice(api, ref=ref, tenant=tenant)
    assert code == 201
    tick(api, 0)
    assert view(api, row["id"])["state"] == "dead"
    return row["id"]


def replay(api, source, ticket="R-1", second=30):
    return api("/outbox/replay", {"id": source, "ticket": ticket, "at": at(second)})


def lineage(api, ident):
    return api(f"/outbox/lineage?id={ident}")


def test_late_shift_measures_retry_delays_from_actual_delivery(depot):
    api, scripts, seen = depot
    scripts["late"] = [429, 503, 204]
    oid = notice(api, ref="late")[1]["id"]
    assert tick(api, 100) == 1
    assert view(api, oid)["due"] == int(BASE.timestamp()) + 105
    assert tick(api, 104) == 0
    assert tick(api, 117) == 1
    assert view(api, oid)["due"] == int(BASE.timestamp()) + 132
    assert [tick(api, 131), tick(api, 132)] == [0, 1]
    assert [s["attempt"] for s in seen] == [1, 2, 3]
    assert [(a["at"], a["status"]) for a in view(api, oid)["attempts"]] == [
        (int(BASE.timestamp()) + t, status) for t, status in [(100, 429), (117, 503), (132, 204)]]


def test_parallel_old_and_new_desk_resends_agree_on_equivalent_slips_and_offsets(depot):
    api, _, _ = depot
    root = dead(depot)
    stamp = (BASE + timedelta(seconds=30)).astimezone(timezone(timedelta(hours=8))).isoformat()
    def old():
        return api("/v1/resend", {"receipt": root, "slip": "caseA", "when": stamp})
    def web():
        return replay(api, root, " caseA ")
    results = burst([old, web] * 4)
    assert sorted(status for status, _ in results) == [200] * 7 + [201]
    returned = [row for _, row in results]
    assert all(row == returned[0] for row in returned)
    assert old() == (200, returned[0])


def test_redirect_is_final_while_another_receipt_retries_across_utc_midnight(depot):
    api, scripts, seen = depot
    scripts.update(moved=[307], later=[503, 204])
    moved = notice(api, ref="moved", due=at(-2))[1]["id"]
    later = notice(api, ref="later", due=at(-2))[1]["id"]
    assert tick(api, -2) == 2
    assert [r["id"] for r in seen].count(moved) == 1
    assert view(api, moved)["state"] == "dead"
    assert [tick(api, 2), tick(api, 3)] == [0, 1]
    assert [a["status"] for a in view(api, later)["attempts"]] == [503, 204]
    assert api("/outbox/report?tenant=west&day=2025-01-31")[1]["statuses"] == {"307": 1, "503": 1}
    assert api("/outbox/report?tenant=west&day=2025-02-01")[1]["statuses"] == {"204": 1}


def test_lineage_from_the_newest_waiting_receipt_includes_prior_attempts(depot):
    api, _, _ = depot
    root = dead(depot)
    child = replay(api, root)[1]["id"]
    expected = {"root": root, "jobs": [root, child], "attempts": 1, "latest_state": "waiting"}
    assert lineage(api, child) == (200, expected)
    assert lineage(api, root) == (200, expected)
    assert api(f"/v1/trace?receipt={child}") == (200, {
        "first": root, "receipts": [root, child], "sent": 1, "state": "waiting"})


def test_competing_slips_only_create_one_successor(depot):
    api, _, _ = depot
    root = dead(depot)
    results = burst([lambda i=i: replay(api, root, f"R-{i}") for i in range(8)])
    assert sorted(status for status, _ in results) == [201] + [409] * 7
    assert all(r == {"error": "successor"} for status, r in results if status == 409)
    child = next(row["id"] for status, row in results if status == 201)
    assert replay(api, root, "later") == (409, {"error": "successor"})
    assert lineage(api, root)[1]["jobs"] == [root, child]


def test_refused_ticket_remains_free_for_an_eligible_source(depot):
    api, _, _ = depot
    first = dead(depot, "first")
    second = dead(depot, "second")
    replay(api, first, "issued")
    assert replay(api, first, "spare") == (409, {"error": "successor"})
    assert replay(api, second, "spare")[0] == 201


def quiet(api, ticket, begin, end, tenant="west", topic="new"):
    return api("/outbox/quiet", {"tenant": tenant, "topic": topic, "ticket": ticket,
                                "from": at(begin), "until": at(end)})


def reopen(api, ticket, tenant="west"):
    return api("/outbox/reopen", {"tenant": tenant, "ticket": ticket})


def plan(api, job, as_of=None):
    route = f"/outbox/plan?id={job}"
    if as_of is not None:
        route += f"&as_of={at(as_of)}"
    return api(route)


def epoch(delta):
    return int(BASE.timestamp()) + delta


def test_plan_traces_overlaps_nested_slips_and_touching_receptions(depot):
    api, _, seen = depot
    oid = notice(api, due=at(11))[1]["id"]
    for ticket, start, end in [("C", 21, 29), ("B", 7, 21), ("z", 5, 25),
                                ("a", 5, 16), ("nested", 12, 14), ("done", 0, 11), ("later", 30, 40)]:
        quiet(api, ticket, start, end)
    assert plan(api, oid) == (200, {"id": oid, "due": epoch(11), "next": epoch(29),
                                    "holds": ["a", "z", "B", "nested", "C"]})
    assert plan(api, oid, 29)[1] == {"id": oid, "due": epoch(11), "next": epoch(29), "holds": []}
    assert (view(api, oid)["attempts"], seen) == ([], [])


def test_late_tick_observes_the_current_window_and_same_ref_can_deliver_to_other_desks(depot):
    api, _, seen = depot
    delayed = notice(api, ref="batch")[1]["id"]
    notice(api, ref="batch", tenant="east")
    notice(api, ref="batch", topic="close")
    quiet(api, "morning", 0, 5)
    quiet(api, "second", 9, 13)
    assert tick(api, 10) == 2
    assert sorted((s["tenant"], s["topic"]) for s in seen) == [("east", "new"), ("west", "close")]
    assert view(api, delayed)["attempts"] == []
    assert tick(api, 13) == 1
    assert plan(api, delayed)[1] == {"id": delayed, "due": epoch(0), "next": None, "holds": []}


def test_retry_waits_without_spending_an_attempt_and_restarts_backoff_from_real_send(depot):
    api, scripts, seen = depot
    scripts["returns"] = [429, 503, 204]
    oid = notice(api, ref="returns")[1]["id"]
    assert tick(api, 0) == 1
    quiet(api, "clean", 5, 20)
    assert (tick(api, 5), tick(api, 19)) == (0, 0)
    assert plan(api, oid)[1] == {"id": oid, "due": epoch(5), "next": epoch(20), "holds": ["clean"]}
    assert tick(api, 25) == 1
    assert view(api, oid)["due"] == epoch(40)
    assert [tick(api, 39), tick(api, 40)] == [0, 1]
    assert [p["attempt"] for p in seen] == [1, 2, 3]
    assert [a["at"] for a in view(api, oid)["attempts"]] == [epoch(0), epoch(25), epoch(40)]


def test_cancelling_one_overlapping_slip_keeps_its_neighbour_and_original_filing(depot):
    api, _, seen = depot
    oid = notice(api, due=at(8))[1]["id"]
    assert quiet(api, "desk", 2, 20)[0] == 201
    assert quiet(api, "extra", 15, 30)[0] == 201
    assert quiet(api, "desk", 2, 21) == (409, {"error": "ticket"})
    assert reopen(api, "extra")[1]["active"] is False
    assert plan(api, oid)[1]["next"] == epoch(20)
    assert quiet(api, "extra", 15, 30)[0:1] == (200,)
    assert reopen(api, "extra")[1]["active"] is False
    assert (tick(api, 16), len(seen)) == (0, 0)
    assert tick(api, 20) == 1


def test_original_and_manual_resend_use_the_same_receiving_shift_and_separate_histories(depot):
    api, scripts, seen = depot
    root = dead(depot, "handoff")
    quiet(api, "closed", 25, 50)
    scripts["handoff"] = [204]
    code, child = replay(api, root, ticket="reissue", second=30)
    assert code == 201
    oid = child["id"]
    assert plan(api, root)[1]["next"] is None
    assert plan(api, oid)[1] == {"id": oid, "due": epoch(30), "next": epoch(50), "holds": ["closed"]}
    assert [tick(api, 30), tick(api, 50)] == [0, 1]
    assert [(row["id"], row["attempt"]) for row in seen] == [(root, 1), (oid, 1)]
    assert lineage(api, oid)[1] == {"root": root, "jobs": [root, oid], "attempts": 2, "latest_state": "delivered"}


def test_filing_identity_uses_absolute_time_and_each_receiver_owns_its_ticket(depot):
    api, _, _ = depot
    assert quiet(api, "Q", 4, 4) == (400, {"error": "bad_window"})
    assert quiet(api, "Q", 4, 9)[0] == 201
    offset = timezone(timedelta(hours=8))
    local = lambda sec: (BASE + timedelta(seconds=sec)).astimezone(offset).isoformat()
    status, prior = api("/outbox/quiet", {"tenant": "west", "topic": "new", "ticket": " Q ",
                                         "from": local(4), "until": local(9)})
    assert (status, prior) == (200, {"tenant": "west", "topic": "new", "ticket": "Q", "from": epoch(4), "until": epoch(9), "active": True})
    assert quiet(api, "Q", 4, 9, topic="close") == (409, {"error": "ticket"})
    assert quiet(api, "Q", 2, 6, tenant="east")[0] == 201
    assert reopen(api, "Q", tenant="east")[1]["tenant"] == "east"
    assert quiet(api, "Q", 4, 9)[1]["active"] is True


def test_old_night_slip_stays_cancelled_when_reprinted_and_releases_waiting_delivery(depot):
    api, _, seen = depot
    begin = 86400 + 5 * 3600 + 3 * 60
    end = begin + 30 * 60
    oid = notice(api, due=at(begin))[1]["id"]
    route = "/v1/quiet-shift"
    labels = {"account": "west", "kind": "new", "slip": "night", "minutes": "30"}
    status, receipt = api(route, {**labels, "opens": "2025-02-01T23:56:00-05:00", "after": "7"})
    assert status == 201
    assert receipt == {"tenant": "west", "topic": "new", "ticket": "night", "active": True,
                       "from": epoch(begin), "until": epoch(end)}
    assert api(route, {**labels, "begins": "2025-02-02T07:03:00+02:00"}) == (200, receipt)
    assert quiet(api, "night", begin, end) == (200, receipt)
    assert plan(api, oid)[1]["next"] == epoch(end)
    assert tick(api, begin) == 0
    cancelled = {**receipt, "active": False}
    assert reopen(api, "night") == (200, cancelled)
    assert api(route, {**labels, "begins": "2025-02-02T07:03:00+02:00"}) == (200, cancelled)
    assert plan(api, oid, begin + 1)[1] == {"id": oid, "due": epoch(begin), "next": epoch(begin + 1), "holds": []}
    assert [tick(api, begin + 1), tick(api, end)] == [1, 0]
    assert [(p["id"], p["attempt"]) for p in seen] == [(oid, 1)]
