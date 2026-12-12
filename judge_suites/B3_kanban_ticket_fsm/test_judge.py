import random
from race import burst


def card(api, lane="copy"):
    status, row = api("/board/create", {"lane": lane, "title": "Ticket"})
    assert status == 201
    return row


def test_vacant_numbers_are_reused_in_each_interleaved_lane(api):
    rng = random.Random(908)
    lanes = {name: [] for name in ("制作", "layout", "City")}
    for _ in range(8):
        for name, rows in lanes.items():
            rows.append(card(api, name))
    empties = {}
    for name, rows in lanes.items():
        empties[name] = sorted(rng.sample(range(1, 8), 3))
        for number in reversed(empties[name]):
            assert api("/board/archive", {"id": rows[number - 1]["id"]})[0] == 200
    for pos in range(3):
        for name, rows in lanes.items():
            replacement = card(api, name)
            assert replacement["number"] == empties[name][pos]
            assert replacement["id"] not in {row["id"] for row in rows}


def test_dependency_across_shifts(api):
    ids = [card(api)["id"] for _ in range(6)]
    for a, b in zip(ids, ids[1:]):
        assert api("/board/needs", {"id": a, "needs": b})[0] == 200
    assert api("/board/needs", {"id": ids[-1], "needs": ids[0]})[0] == 409
    assert api("/board/card?id=" + str(ids[-1]))[1]["needs"] == []


def test_reuse_never_reactivates_archived_id_or_dependency(api):
    retired, child = card(api), card(api)
    api("/board/needs", {"id": child["id"], "needs": retired["id"]})
    api("/board/archive", {"id": retired["id"]})
    replacement = card(api)
    assert replacement["id"] != retired["id"] and replacement["number"] == retired["number"]
    assert api(f"/board/card?id={retired['id']}")[0] == 404
    for state in ("active", "done"):
        assert api("/board/move", {"id": child["id"], "state": state})[0] == 200


def limit(api, value, lane="copy"):
    return api("/board/capacity", {"lane": lane, "limit": value})


def move(api, ident, state="active"):
    return api("/board/move", {"id": ident, "state": state})


def test_zero_then_one_seat_is_shared_by_desktop_and_handheld(api):
    assert limit(api, 0)[0] == 200
    a, b = card(api)["id"], card(api)["id"]
    assert move(api, a) == (409, {"error": "capacity"})
    assert api(f"/board/card?id={a}")[1]["state"] == "open"
    assert limit(api, 1)[0] == 200 and move(api, a)[0] == 200
    assert api("/v1/column", {"ticket": b, "column": "working"}) == (409, {"error": "capacity"})
    assert move(api, a, "done")[0] == 200
    assert api("/v1/column", {"ticket": b, "column": "working"})[0] == 200


def test_batch_cannot_use_a_prerequisite_that_would_close_later_in_that_commit(api):
    parent, child = card(api, "print")["id"], card(api, "art")["id"]
    assert api("/board/needs", {"id": child, "needs": parent})[0] == 200
    assert api("/batch/move", {"ids": f"{parent},{child}", "state": "active"})[0] == 200
    before = api("/board/audit")[1]["events"]
    for order in [(parent, child), (child, parent)]:
        assert api("/batch/move", {"ids": ",".join(map(str, order)), "state": "done"})[0] == 409
        assert [api(f"/board/card?id={i}")[1]["state"] for i in order] == ["active", "active"]
    assert api("/board/audit")[1]["events"] == before
    assert api("/v1/column", {"ticket": parent, "column": "closed"})[0] == 200
    assert api("/batch/move", {"ids": f"{child},{child}", "state": "done"})[0] == 200
    assert api("/board/audit")[1]["events"][len(before):] == [
        f"{parent}:state:active->done", f"{child}:state:active->done"]


def test_competing_admissions_never_exceed_one_remaining_slot(api):
    ids = [card(api)["id"] for _ in range(8)]
    limit(api, 1)
    statuses = burst([lambda i=i: move(api, i)[0] for i in ids])
    assert sorted(statuses) == [200] + [409] * 7


def relay(api, outgoing, incoming):
    return api("/board/relay", {"out": outgoing, "in": incoming})


def test_relay_switches_one_occupied_seat_and_reprints_its_receipt(api):
    first, second = (card(api)["id"] for _ in range(2))
    limit(api, 1)
    move(api, first)
    start = api("/board/audit")[1]["events"]
    status, receipt = relay(api, first, second)
    assert status == 200
    assert receipt == {"out": api(f"/board/card?id={first}")[1], "in": api(f"/board/card?id={second}")[1]}
    assert (receipt["out"]["state"], receipt["in"]["state"]) == ("done", "active")
    assert relay(api, first, second) == (200, receipt)
    assert api("/board/audit")[1]["events"] == start + [f"{first}:state:active->done", f"{second}:state:open->active"]


def test_relay_rejection_across_two_lanes_keeps_the_outgoing_seat(api):
    a = card(api, "print")["id"]
    b = card(api, "layout")["id"]
    move(api, a)
    api("/board/capacity", {"lane": "layout", "limit": 0})
    before = api("/board/audit")[1]
    assert relay(api, a, b) == (409, {"error": "capacity"})
    assert (api(f"/board/card?id={a}")[1]["state"], api("/board/audit")[1]) == ("active", before)
    api("/board/capacity", {"lane": "layout", "limit": 1})
    assert relay(api, a, b)[0] == 200
    assert (api("/board/capacity?lane=print")[1]["active"], api("/board/capacity?lane=layout")[1]["active"]) == (0, 1)


def test_relay_obeys_an_unfinished_predecessor_before_admitting_the_next_card(api):
    pred, out, incoming = (card(api)["id"] for _ in range(3))
    api("/board/needs", {"id": out, "needs": pred})
    move(api, out)
    before = api("/board/audit")[1]
    assert relay(api, out, incoming) == (409, {"error": "waiting"})
    assert api("/board/audit")[1] == before
    move(api, pred)
    move(api, pred, "done")
    assert relay(api, out, incoming)[0] == 200


def test_half_finished_handover_and_reused_paper_number_are_not_replays(api):
    out, incoming = (card(api)["id"] for _ in range(2))
    move(api, out)
    assert relay(api, out, out) == (400, {"error": "same_card"})
    move(api, out, "done")
    assert relay(api, out, incoming) == (409, {"error": "state"})
    api("/board/archive", {"id": out})
    card(api)
    assert relay(api, out, incoming) == (404, {"error": "missing"})
    assert api(f"/board/card?id={incoming}")[1]["state"] == "open"


def test_handheld_labels_control_relay_roles_and_reprint_on_either_station(api):
    outgoing, incoming = (card(api)["id"] for _ in range(2))
    limit(api, 1)
    move(api, outgoing)
    route = "/v1/relay-slip"
    start = api("/board/audit")[1]["events"]
    assert api(route, {"first": f"IN:{incoming}", "second": f"IN:{outgoing}"}) == (400, {"error": "bad_slip"})
    assert api("/board/audit")[1]["events"] == start
    status, receipt = api(route, {"first": f"IN:{incoming}", "second": f"OUT:{outgoing}"})
    assert status == 200
    assert (receipt["out"]["id"], receipt["out"]["state"], receipt["in"]["id"], receipt["in"]["state"]) == (
        outgoing, "done", incoming, "active")
    assert api(route, {"first": f"OUT:{outgoing}", "second": f"IN:{incoming}"}) == (200, receipt)
    assert relay(api, outgoing, incoming) == (200, receipt)
    assert api("/board/audit")[1]["events"] == start + [
        f"{outgoing}:state:active->done", f"{incoming}:state:open->active"]
