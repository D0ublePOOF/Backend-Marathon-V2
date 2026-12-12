import base64
import hashlib
import hmac
import json
import random
import secrets
import sys

import pytest
from race import burst
from transport import editions


def session(key, tenant, sub):
    def segment(raw):
        return base64.urlsafe_b64encode(raw).decode().rstrip("=")
    def part(obj):
        return segment(json.dumps(obj, separators=(",", ":")).encode())
    head = part({"alg": "HS256", "typ": "JWT"})
    fields = part(dict(iss="staff-directory", aud="desk", sub=sub, tenant=tenant))
    payload = f"{head}.{fields}"
    return payload + "." + segment(hmac.digest(key.encode(), payload.encode(), hashlib.sha256))


@pytest.fixture(scope="session")
def operator():
    with editions(["node", "__hidden_judge__/lifecycle.js"], DIRECTORY_PYTHON=sys.executable) as spawn:
        yield spawn


@pytest.fixture
def office(tmp_path, operator):
    key = secrets.token_hex(32)
    book = {
        "roster": 1, "edition": 1,
        "catalog": {"display": ["report", "draft", "review", "publish"], "roles": {
            "writer": {"actions": ["draft"]}, "proof": {"actions": ["review"]},
            "editor": {"actions": ["publish"], "includes": ["proof"]},
            "deputy": {"includes": ["editor"]}, "auditor": {"actions": ["report"]},
        }},
        "tenants": {"east": {"members": [{"user": "ann", "roles": ["writer"], "shift": 12}]}},
    }
    path = tmp_path / "current.json"
    def publish():
        staging = path.with_suffix(".next")
        staging.write_text(json.dumps(book), "utf-8")
        staging.replace(path)
    publish()
    request = operator({"key": key, "directory": str(path)})
    def get(route="/desk/v2", tenant="east", user="ann"):
        return request("GET", route, headers={"Authorization": "Bearer " + session(key, tenant, user)})
    yield book, publish, get


def test_handset_import(office):
    book, publish, get = office
    east_user(book).update(roles=[], roster="  writer | proof |writer")
    rng = random.Random(41619)
    names = ["writer", "proof", "editor"]
    for i in range(8):
        selected = rng.sample(names, k=2)
        book["tenants"]["east"]["members"].append({"user": f"desk{i}", "roster": "|".join(selected), "shift": i})
    publish()
    assert get("/handset/v1")[1]["choices"] == [{"code": "draft"}, {"code": "review"}]
    for row in book["tenants"]["east"]["members"][1:]:
        codes = set()
        for name in row["roster"].split("|"):
            codes.update({"writer": ["draft"], "proof": ["review"], "editor": ["review", "publish"]}[name])
        assert get(user=row["user"])[1]["actions"] == [s for s in book["catalog"]["display"] if s in codes]


def test_deputy_rotations(office):
    book, publish, get = office
    roles = book["catalog"]["roles"]
    roles["observer"] = {"includes": ["proof"]}
    roles["proof"]["includes"] = ["observer", "auditor"]
    roles["deputy"]["includes"] = ["observer", "editor"]
    east_user(book)["roles"] = ["deputy"]
    publish()
    assert get()[1]["actions"] == ["report", "review", "publish"]
    assert get("/desk/action/review") == (200, {"available": True})


def test_begin_relief(office):
    book, publish, get = office
    row = book["tenants"]["east"]["members"][0]
    row["relief"] = [{"from": 12, "until": 16, "actions": ["publish", "review"]}]
    row["withdrawn"] = ["publish"]
    publish()
    assert get()[1]["actions"] == ["draft", "review"]
    row["shift"] = 16
    book["roster"] += 1
    publish()
    assert get()[1]["actions"] == ["draft"]


def test_reissued_display_order_changes_live_menu_and_reopens_an_omitted_action(office):
    book, publish, get = office
    book["catalog"]["roles"]["operator"] = {"actions": ["draft", "review", "report", "publish"]}
    east_user(book)["roles"] = ["operator"]
    book["catalog"]["display"] = ["report", "draft", "review"]
    publish()
    assert get()[1]["actions"] == ["report", "draft", "review"]
    book["catalog"]["display"] = ["review", "draft", "review"]
    publish()
    assert get("/handset/v1")[1]["choices"] == [{"code": "review"}, {"code": "draft"}]
    assert get("/desk/action/report")[0] == 403
    assert get("/desk/snapshot")[1]["available"] == 2
    book["catalog"]["display"] = ["draft", "publish", "report", "review"]
    publish()
    assert get()[1]["actions"] == ["draft", "publish", "report", "review"]
    assert get("/desk/action/report")[0] == 200
    assert get("/desk/handover?shift=12")[1]["kept"] == ["draft", "publish", "report", "review"]


def east_user(book):
    return book["tenants"]["east"]["members"][0]


def overrides(book, **roles):
    book["tenants"]["east"]["role_overrides"] = roles


def test_branch_replaces_both_grants_and_bases_of_a_role(office):
    book, publish, get = office
    east_user(book)["roles"] = ["editor"]
    overrides(book, editor={"actions": ["report"]})
    publish()
    assert get()[1]["actions"] == ["report"]
    assert get("/desk/action/review")[0] == 403
    overrides(book, editor={})
    publish()
    assert get("/handset/v1")[1]["choices"] == []
    assert get("/desk/snapshot")[1]["available"] == 0


def test_branch_can_replace_publication_without_changing_issue_labels(office):
    book, publish, get = office
    assert get()[1]["actions"] == ["draft"]
    overrides(book, writer={"actions": ["publish"]})
    publish()
    assert get("/desk/action/publish") == (200, {"available": True})
    assert get("/desk/snapshot")[1]["roster"] == 1


def test_exact_switch_between_overlapping_relief_teams(office):
    book, publish, get = office
    east_user(book)["relief"] = [
        {"from": 8, "until": 15, "actions": ["report", "publish"]},
        {"from": 15, "until": 20, "actions": ["publish", "review"]}]
    publish()
    row = get("/desk/handover?shift=15")[1]
    assert (row["gained"], row["lost"], row["kept"]) == (["review"], ["report"], ["draft", "publish"])


def test_handset_issues_use_legacy_comparison_fields(office):
    book, publish, get = office
    overrides(book, writer={"actions": ["report", "draft"]})
    book.update(edition=4, roster=7)
    publish()
    assert get("/handset/v1/handover?shift=12")[1] == {
        "organisation": "east", "badge": "ann", "roster": 7, "revision": 4, "from": 12, "to": 12,
        "add": [], "remove": [], "keep": [{"code": "report"}, {"code": "draft"}]}


def journal_row(ticket, shift, number, kind, **fields):
    return {"ticket": ticket, "shift": shift, "number": number, "kind": kind, **fields}


def slot_sheet(get, shift, user="ann"):
    return get(f"/desk/worklist?shift={shift}", user=user)


def workrow(ticket, action):
    return {"ticket": ticket, "action": action}


def test_worklist_merges_two_journals_in_business_order_and_excludes_future_changes(office):
    book, publish, get = office
    branch = book["tenants"]["east"]
    branch["work_log"] = [journal_row("B", 12, 5, "open", owner="ann", action="draft"),
                          journal_row("A", 13, 1, "close")]
    branch["paper_orders"] = [
        {"ref": "B", "slot": 12, "seq": 5, "op": "O", "staff": "ann", "job": "draft"},
        {"ref": "A", "slot": 11, "seq": 17, "op": "O", "staff": "ann", "job": "draft"}]
    publish()
    assert slot_sheet(get, 12) == (200, {"shift": 12, "ready": [workrow("A", "draft"), workrow("B", "draft")], "parked": []})
    assert slot_sheet(get, 13)[1]["ready"] == [workrow("B", "draft")]


def test_closed_ticket_reopens_for_its_last_actual_holder(office):
    book, publish, get = office
    branch = book["tenants"]["east"]
    branch["members"].extend([{"user": who, "roles": ["writer"], "shift": 12} for who in ("ben", "cy")])
    branch["work_log"] = [journal_row("R", 10, 1, "open", owner="ann", action="draft"),
                          journal_row("R", 10, 2, "handover", owner="ben"), journal_row("R", 11, 1, "close"),
                          journal_row("R", 11, 2, "handover", owner="cy"), journal_row("R", 12, 1, "reopen")]
    publish()
    assert slot_sheet(get, 11, "ben")[1]["ready"] == []
    assert slot_sheet(get, 12, "ben")[1]["ready"] == [workrow("R", "draft")]
    assert [slot_sheet(get, 12, who)[1]["ready"] for who in ("ann", "cy")] == [[], []]


def test_temporary_station_menu_changes_work_buckets_at_the_target_shift(office):
    book, publish, get = office
    branch = book["tenants"]["east"]
    east_user(book)["relief"] = [{"from": 14, "until": 16, "actions": ["review", "publish"]}]
    east_user(book)["withdrawn"] = ["publish"]
    branch["work_log"] = [journal_row("Q", 10, 1, "open", owner="ann", action="review"),
                          journal_row("P", 10, 2, "open", owner="ann", action="publish")]
    publish()
    assert slot_sheet(get, 14)[1] == {"shift": 14, "ready": [workrow("Q", "review")], "parked": [workrow("P", "publish")]}
    assert slot_sheet(get, 16)[1] == {"shift": 16, "ready": [], "parked": [workrow("Q", "review"), workrow("P", "publish")]}
    assert get()[1]["actions"] == ["draft"]


def test_handset_reprints_an_old_slip_in_opening_order_after_transfers(office):
    book, publish, get = office
    branch = book["tenants"]["east"]
    branch["paper_orders"] = [
        {"ref": "H", "slot": 9, "seq": 1, "op": "O", "staff": "ben", "job": "draft"},
        {"ref": "W", "slot": 9, "seq": 2, "op": "O", "staff": "ann", "job": "review"},
        {"ref": "N", "slot": 9, "seq": 3, "op": "O", "staff": "ann", "job": "draft"},
        {"ref": "H", "slot": 13, "seq": 1, "op": "T", "staff": "ann"}]
    branch["members"].append({"user": "ben", "roles": ["writer"], "shift": 12})
    publish()
    assert get("/handset/v1/worklist?shift=13") == (200, {"slot": 13, "todo": [
        {"ref": "H", "job": "draft"}, {"ref": "N", "job": "draft"}], "carry": [{"ref": "W", "job": "review"}]})


def test_corrected_release_with_unchanged_issue_numbers_updates_history_and_local_menu(office):
    book, publish, get = office
    branch = book["tenants"]["east"]
    branch["work_log"] = [journal_row("X", 11, 1, "open", owner="ann", action="draft"),
                          journal_row("Y", 11, 2, "open", owner="ann", action="review")]
    publish()
    assert slot_sheet(get, 12)[1]["ready"] == [workrow("X", "draft")]
    branch["role_overrides"] = {"writer": {"includes": ["proof"]}}
    branch["work_log"].append(journal_row("X", 12, 1, "close"))
    publish()
    assert slot_sheet(get, 12) == (200, {"shift": 12, "ready": [workrow("Y", "review")], "parked": []})
    assert get("/handset/v1/worklist?shift=11")[1]["carry"] == [{"ref": "X", "job": "draft"}]
