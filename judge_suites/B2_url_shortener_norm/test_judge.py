import random
import pytest
from transport import editions
from race import burst

NOW = 1735689600000


@pytest.fixture(scope="session")
def operator():
    with editions(["node", "__hidden_judge__/lifecycle.js"], LINK_EDITION_TIME=str(NOW)) as spawn:
        yield spawn


@pytest.fixture
def api(operator):
    return operator()


def put(api, path, alias=None, **other):
    return api("POST", "/api/links", {"target": "https://EXAMPLE.test" + path, "alias": alias, **other})


def test_target_identity_normalizes_keys_but_keeps_path_and_value_spelling(api):
    path = "/Shop?z=1&a=Red&a=Blue#proof"
    status, first = put(api, path)
    assert status == 201
    assert put(api, "/Shop?a=Red&a=Blue&z=1#later") == (200, first)
    distinct = ["/shop?a=Red&a=Blue&z=1", "/Shop?a=red&a=Blue&z=1", "/Shop?a=Blue&a=Red&z=1"]
    codes = {first["code"]}
    for target in distinct:
        status, row = put(api, target)
        assert status == 201 and row["code"] not in codes
        codes.add(row["code"])


def test_rejected_explicit_name_leaves_the_first_printed_card_as_primary(api):
    url = "https://example.test/Sheet?a=1"
    assert api("POST", "/v1/cards", {"destination": url, "short": "First"})[0] == 201
    assert put(api, "/Sheet?a=1", "Second")[0] == 201
    for invalid in ["", "  ", 9]:
        assert api("POST", "/api/links", {"target": url, "alias": invalid})[0] == 400
    assert put(api, "/elsewhere", "first")[0] == 409
    status, chosen = put(api, "/Sheet?a=1#after")
    assert (status, chosen["code"], chosen["target"]) == (200, "First", url)
    assert api("GET", "/go/SECOND") == (302, url)
    assert api("GET", "/api/stats/First")[1]["clicks"] == 0


def test_old_and_new_reports_share_counter(api):
    put(api, "/e", "Wire")
    packets = [api("GET", path) for path in ["/r/wire", "/go/WIRE", "/go/Wire"]]
    assert [p[0] for p in packets] == [302] * 3
    assert api("GET", "/api/stats/wIRE")[1] == {"code": "Wire", "clicks": 3, "daily": {"2025-01-01": 3}}


def test_old_historical_proof_and_live_reader_use_different_clocks(api):
    url = "https://example.test/archive"
    put(api, "/archive", "archive", expires=NOW - 5)
    old = api("POST", "/v1/proof-sheet", {"cards": "archive", "millis": str(NOW - 6)})
    assert old[1]["cards"] == [{"short": "archive", "result": "ready", "destination": url}]
    assert api("GET", "/go/archive")[0] == 410
    latest = api("POST", "/api/print/proof", {"codes": ["archive"]})
    assert latest[1]["rows"] == [{"code": "archive", "state": "expired", "target": None}]
    assert api("GET", "/api/stats/archive")[1] == {"code": "archive", "clicks": 0, "daily": {}}


def test_simultaneous_card_prints(api):
    rng = random.Random(74)
    names = ["".join(rng.choice([c.upper(), c.lower()]) for c in "spring") for _ in range(18)]
    codes = burst([lambda n=n: put(api, "/section/" + n, n)[0] for n in names])
    assert sorted(codes) == [201] + [409] * 17


def test_proof_groups_register_and_missing_names_by_first_appearance(api):
    put(api, "/north", "North")
    proof = api("POST", "/api/print/proof", {"codes": [" none ", "NORTH", "NONE", "north"]})[1]
    assert proof == {"rows": [
        {"code": "none", "state": "missing", "target": None},
        {"code": "North", "state": "ready", "target": "https://example.test/north"},
    ], "totals": {"ready": 1, "expired": 0, "missing": 1}}


def plate(api, before, after, at=NOW):
    def sheet(pairs):
        return [{"slot": slot, "code": code} for slot, code in pairs]
    return api("POST", "/api/print/changes", {"before": sheet(before), "after": sheet(after), "as_of": at})


def test_plate_changes_follow_positions_and_compare_destinations(api):
    for alias, path in [("Mint", "/A"), ("Copy", "/A"), ("Rose", "/B"), ("Blue", "/C")]:
        assert put(api, path, alias)[0] == 201
    before = [(" head ", "Mint"), ("side", "Rose"), ("foot", "Blue")]
    after = [("right", "Mint"), ("foot", "Rose"), ("head", "Copy"), ("left", "Blue")]
    assert plate(api, before, after) == (200, {"rows": [
        {"slot": "side", "action": "drop"}, {"slot": "foot", "action": "replace"},
        {"slot": "right", "action": "add"}, {"slot": "left", "action": "add"}]})


def test_print_day_and_equal_deadline_choose_hold_for_the_new_plate(api):
    assert put(api, "/live", "Live")[0] == 201
    assert put(api, "/soon", "Soon", expires=NOW)[0] == 201
    before = [("fold", "Soon"), ("rail", "unused")]
    after = [("fold", "soon"), ("rail", "Live"), ("gap", "Absent")]
    assert plate(api, before, after) == (200, {"rows": [
        {"slot": "fold", "action": "hold"}, {"slot": "rail", "action": "replace"},
        {"slot": "gap", "action": "hold"}]})
    assert plate(api, [], [("fold", "Soon")], NOW - 1) == (200, {"rows": [{"slot": "fold", "action": "add"}]})


def test_rejected_layout_can_be_corrected_without_creating_reader_traffic(api):
    assert put(api, "/ok", "Card")[0] == 201
    prior = api("GET", "/api/stats/Card")
    assert plate(api, [], [("Mid", "Card"), (" Mid ", "Card")])[0] == 400
    assert plate(api, [("First", "bad/code")], [("Mid", "Card")])[0] == 400
    assert plate(api, [], [("Mid", "Card"), ("mid", "Card")]) == (200, {"rows": [
        {"slot": "Mid", "action": "add"}, {"slot": "mid", "action": "add"}]})
    assert api("GET", "/api/stats/Card") == prior
