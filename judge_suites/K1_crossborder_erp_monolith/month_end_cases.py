"""Monthly settlement cases. Each case owns its own business accounts."""

from fractions import Fraction
from itertools import combinations, product
from docks import request, successful
from reconciliation_cases import open_order, refund, prepared_settlement, scan


def equal(actual, wanted, stage, public_path=()):
    assert actual == wanted, f"{stage}: expected {wanted!r}, got {actual!r}"


def sold(s, t, warehouses, units=None, lane="standard"):
    stock = dict(zip(warehouses, units or [1] * len(warehouses)))
    successful(s, "open", t, stock=stock)
    successful(s, "sale", t, order="A", units=sum(stock.values()), unit_minor="1", rate="1", lane=lane)
    return list(stock.items())


def sheet(charges, names, weights, targets, basis="shipped"):
    return {
        "order": "A",
        "basis": basis,
        "charges": [{"code": c, "minor": str(n), "rate": r} for c, n, r in charges],
        "matrix": {
            "weights": {
                c: {w: str(v) for w, v in zip(names, row) if v} for (c, _, _), row in zip(charges, weights)
            },
            "columns": {w: str(n) for w, n in zip(names, targets)},
        },
    }


def exact_for(data, warehouses):
    components = sorted(data["charges"], key=lambda row: row["code"])
    values = []
    for entry in components:
        code = entry["code"]
        amount = int(entry["minor"]) * Fraction(entry["rate"])
        weights = [n * int(data["matrix"]["weights"][code].get(w, "0")) for w, n in warehouses]
        assert sum(weights) or not amount, "fixture has no weights"
        values.append([amount * n / (sum(weights) or 1) for n in weights])
    return components, values


def oracle(values, targets):
    # This independent enumerator is used on small published-style sheets; it does not
    # share the reference solution's augmenting path algorithm or traverse its residual graph.
    options = []
    for row in values:
        floor = [n.numerator // n.denominator for n in row]
        need = round(sum(row)) - sum(floor)
        free = [j for j, n in enumerate(row) if n.denominator != 1]
        options.append([[n + (j in take) for j, n in enumerate(floor)] for take in combinations(free, need)])
    candidates = []
    for grid in product(*options):
        if list(map(sum, zip(*grid))) != targets:
            continue
        cost = sum(abs(n - exact) for row, raw in zip(grid, values) for n, exact in zip(row, raw))
        candidates.append((cost, tuple(-n for row in grid for n in row), grid))
    return min(candidates) if candidates else None


def check_matrix(answer, data, warehouses, stage):
    status, body = answer
    equal(status, 200, f"{stage} receipt: {body}")
    charges, raw = exact_for(data, warehouses)
    names = [w for w, _ in warehouses]
    target = [int(data["matrix"]["columns"][w]) for w in names]
    grid = body.get("matrix")
    assert isinstance(grid, list), f"{stage}: receipt has no cent sheet"
    equal([r.get("code") for r in grid], [c["code"] for c in charges], stage + " fee order", ("matrix",))
    table = []
    for i, (row, entry) in enumerate(zip(grid, charges)):
        cells = row.get("cells", [])
        equal(
            [c.get("warehouse") for c in cells], names, stage + " warehouse order for " + entry["code"],
            ("matrix", i, "cells"),
        )
        amounts = [c.get("minor") for c in cells]
        assert all(
            isinstance(v, str) and v.lstrip("-").isdigit() for v in amounts
        ), f"{stage}: invalid cent amounts {amounts}"
        cast = list(map(int, amounts))
        for j, (value, x) in enumerate(zip(cast, raw[i])):
            lo = x.numerator // x.denominator
            hi = -(-x.numerator // x.denominator)
            if not lo <= value <= hi:
                boundary = lo if value < lo else hi
                equal(value, boundary, stage + " nearest permitted cent boundary", ("matrix", i, "cells", j, "minor"))
        equal(sum(cast), round(sum(raw[i])), stage + " total for " + entry["code"], ("matrix", i, "cells"))
        table.append(cast)
    equal(list(map(sum, zip(*table))), target, stage + " warehouse sums", ("matrix", "columns"))
    result = oracle(raw, target)
    assert result is not None, f"{stage}: oracle found no whole-cent sheet"
    error = sum(abs(v - x) for row, xs in zip(table, raw) for v, x in zip(row, xs))
    equal(error, result[0], stage + " global absolute error", ("matrix",))
    for idx, expected in enumerate(result[2]):
        equal(table[idx], expected, stage + " equal-cost priority in " + charges[idx]["code"], ("matrix", idx, "cells"))
    equal(
        [r["minor"] for r in body.get("lines", [])],
        [str(n) for n in target],
        stage + " published warehouse lines",
        ("lines",),
    )
    return body


def grid_requires_an_earlier_fee_to_yield_its_preferred_warehouse(s):
    t = "grid-flow"
    names = ["E", "W", "N"]
    rows = sold(s, t, names)
    data = sheet([("A", 1, "1"), ("B", 1, "1")], names, [[2, 1, 0], [1, 0, 1]], [1, 1, 0])
    check_matrix(request(s, "freight-quote", t, **data), data, rows, "globally feasible assignment")


def grid_minimizes_exact_cost_before_considering_earlier_rows(s):
    t = "grid-cost"
    names = ["E", "W"]
    rows = sold(s, t, names)
    for a, b in [(3, 99), (500000000000000001, 500000000000000002)]:
        other = 2 if a == 3 else 500000000000000000
        data = sheet([("A", 1, "1"), ("B", 1, "1")], names, [[a, other], [b, 1 if a == 3 else other]], [1, 1])
        check_matrix(
            request(s, "freight-quote", t, **data), data, rows, "globally cheapest of two feasible sheets"
        )


def grid_equal_cost_uses_codepoint_rows_and_dispatch_columns(s):
    t = "grid-priority"
    names = ["W", "N", "E"]
    rows = sold(s, t, names, lane="pacific")
    for fees, weights in [
        ([("𐐀", 1, "1"), ("A", 1, "1"), ("\ue000", 1, "1")], [[1, 1, 0], [1, 0, 1], [0, 1, 1]]),
        ([("Z", 1, "1"), ("A", 1, "1"), ("B", 1, "1")], [[0, 1, 1], [1, 1, 0], [1, 0, 1]]),
    ]:
        data = sheet(fees, names, weights, [1, 1, 1])
        check_matrix(request(s, "freight-quote", t, **data), data, rows, "equal-cost sheet on Pacific lane")


def grid_signed_raw_currency_keeps_neighboring_integers_before_row_rounding(s):
    t = "grid-negative"
    names = ["E", "W", "N"]
    rows = sold(s, t, names, [1, 2, 3])
    fees = [("credit", -5, "0.5"), ("fee", 5, "0.5"), ("zero", 0, "1")]
    data = sheet(fees, names, [[2, 2, 1], [1, 3, 4], [0, 0, 0]], [-1, 0, 1])
    check_matrix(request(s, "freight-quote", t, **data), data, rows, "signed unrounded FX obligations")


def grid_rejects_a_group_shortage_without_reserving_the_worksheet(s):
    t = "grid-infeasible"
    names = ["E", "W", "N", "Z"]
    rows = sold(s, t, names)
    fees = [(c, 1, "1") for c in "ABCD"]
    weights = [[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 1, 1], [0, 0, 1, 1]]
    bad = sheet(fees, names, weights, [0, 1, 2, 1])
    assert oracle(exact_for(bad, rows)[1], [0, 1, 2, 1]) is None
    equal(
        request(s, "freight-file", t, ticket="F", revision=1, **bad),
        (409, {"error": "freight_unbalanced"}),
        "subset shortage",
    )
    equal(
        request(s, "freight-view", t, ticket="F"),
        (404, {"error": "freight_note"}),
        "failed worksheet reservation",
    )
    good = sheet(fees, names, weights, [1, 1, 1, 1])
    check_matrix(
        request(s, "freight-file", t, ticket="F", revision=1, **good),
        good,
        rows,
        "same ticket after correction",
    )


def grid_filing_remembers_proportions_across_return_and_reprint(s):
    t = "grid-filing"
    names = ["E", "W"]
    rows = sold(s, t, names, [1, 2])
    charges = [("A", 2, "1"), ("B", 1, "1")]
    data = sheet(charges, names, [[1, 1], [2, 1]], [1, 2], basis="retained")
    first = check_matrix(
        request(s, "freight-file", t, ticket="cut", revision=1, **data),
        data,
        rows,
        "initial dual-margin filing",
    )
    refund(s, t, "return-all", count=3)
    equivalent = sheet(charges[::-1], names, [[14, 7], [4, 4]], [1, 2], basis="retained")
    equal(
        request(s, "freight-file", t, ticket="cut", revision=0, station=1, **equivalent),
        (200, first),
        "frozen normalized proportions",
    )
    changed = sheet(charges, names, [[2, 1], [2, 1]], [1, 2], basis="retained")
    equal(
        request(s, "freight-file", t, ticket="cut", revision=0, **changed),
        (409, {"error": "freight_conflict"}),
        "different proportions before live empty order",
    )
    equal(successful(s, "freight-ledger", t)["warehouses"], {"E": "1", "W": "2"}, "filed column obligations")


def change(s, t, memo, after, rev, rate, *, day=None, voids=None, station=0):
    details = {"memo": memo, "after": after}
    if day is not None:
        details["effective_day"] = day
    if voids is not None:
        details["voids"] = voids
    return request(
        s,
        "settle",
        t,
        return_ref="R",
        destination="N",
        revision=rev,
        rate=rate,
        amendment=details,
        station=station,
    )


def signed(s, t, memo, after, rev, rate, **extra):
    status, body = change(s, t, memo, after, rev, rate, **extra)
    equal(status, 200, f"new dated settlement {memo}: {body}")
    return body


def history(s, t, a, b, known=None, station=0):
    args = {"from": a, "through": b}
    if known is not None:
        args["known"] = known
    return successful(s, "report", t, report="dock_asof", station=station, **args)


def periods(row, ref="R"):
    records = row.get("rows", [])
    for doc in records:
        if doc.get("ref") == ref:
            return [
                (
                    p.get("from"),
                    p.get("through"),
                    p.get("memo"),
                    p.get("rate"),
                    p.get("variance"),
                    p.get("recorded"),
                )
                for p in doc.get("periods", [])
            ]
    raise AssertionError(f"missing settlement {ref}: {records}")


def temporal_late_instruction_does_not_overwrite_a_later_effective_date(s):
    t = "period-double-cut"
    prepared_settlement(s, t)
    signed(s, t, "future", 3, 3, "2", day="2024-03-10")
    signed(s, t, "late", 4, 4, "1.5", day="2024-03-02")
    start, end = "2024-03-08", "2024-03-12"
    equal(
        periods(history(s, t, start, end, 4)),
        [(start, "2024-03-09", None, "1", "0", 3), ("2024-03-10", end, "future", "2", "10", 4)],
        "what was known at 4",
    )
    equal(
        periods(history(s, t, start, end, 5)),
        [(start, "2024-03-09", "late", "1.5", "5", 5), ("2024-03-10", end, "future", "2", "10", 4)],
        "late entry cannot replace the later effective date",
    )
    equal(
        periods(history(s, t, "2024-03-11", end, 5)),
        [("2024-03-11", end, "future", "2", "10", 4)],
        "clipped window uses latest effective date",
    )


def temporal_same_day_annulment_reveals_the_prior_published_instruction(s):
    t = "period-same-day"
    prepared_settlement(s, t)
    day = "2024-02-29"
    signed(s, t, "first", 3, 3, "2", day=day)
    signed(s, t, "second", 4, 4, "1.5", day=day)
    canceled = signed(s, t, "correction", 5, 5, "1.50", voids="second")
    equal((canceled.get("delta"), canceled.get("variance")), ("5", "10"), "last posted adjustment removed")
    equal(
        periods(history(s, t, day, day, 5)),
        [(day, day, "second", "1.5", "5", 5)],
        "before annulment was recorded",
    )
    equal(
        periods(history(s, t, day, day, 6)),
        [(day, day, "first", "2", "10", 4)],
        "previous same-day instruction becomes visible",
    )


def temporal_annulling_a_nonhead_leaves_posted_cash_but_reopens_earlier_days(s):
    t = "period-nonhead"
    prepared_settlement(s, t)
    signed(s, t, "old", 3, 3, "2", day="2024-05-05")
    signed(s, t, "next", 4, 4, "0.50", day="2024-05-15")
    result = signed(s, t, "annul", 5, 5, "2", voids="old")
    equal((result.get("delta"), result.get("variance")), ("0", "-5"), "nonhead annulment on booking ledger")
    equal(
        periods(history(s, t, "2024-05-05", "2024-05-15")),
        [
            ("2024-05-05", "2024-05-14", None, "1", "0", 3),
            ("2024-05-15", "2024-05-15", "next", "0.5", "-5", 5),
        ],
        "business calendar after annulment",
    )
    equal(
        change(s, t, "second-annul", 6, 6, "2", voids="old"),
        (409, {"error": "amend_target"}),
        "already annulled source",
    )
    equal(successful(s, "snapshot", t)["revision"], 6, "rejected cancellation changes no revision")


def temporal_filing_freezes_what_the_desk_knew_when_it_opened_the_packet(s):
    t = "period-freeze"
    prepared_settlement(s, t)
    signed(s, t, "Feb", 3, 3, "2", day="2024-02-15")
    span = {"from": "2024-02-10", "through": "2024-02-19"}
    first = successful(s, "clearance-draft", t, packet="cut", revision=4, window=span)
    filed = successful(s, "report", t, report="dock_asof", packet="cut")
    equal(filed.get("known"), 4, "archived knowledge cut")
    equal(
        periods(filed),
        [("2024-02-10", "2024-02-14", None, "1", "0", 3), ("2024-02-15", "2024-02-19", "Feb", "2", "10", 4)],
        "actual attachment when filed",
    )
    signed(s, t, "earlier", 4, 4, "3", day="2024-02-10")
    s.restart(1)
    equal(
        successful(s, "report", t, report="dock_asof", packet="cut", station=1),
        filed,
        "frozen attachment after late news",
    )
    equal(
        successful(s, "clearance-draft", t, packet="cut", revision=4, window=span),
        first,
        "same frozen interval reprint",
    )
    live = history(s, t, span["from"], span["through"])
    equal(periods(live)[0][2], "earlier", "reopened live report includes later knowledge")
    replaced = request(
        s, "clearance-draft", t, packet="cut", revision=4, window={**span, "from": "2024-02-11"}
    )
    equal(
        replaced,
        (409, {"error": "packet_conflict"}),
        "the old packet cannot acquire a different date interval",
    )


def temporal_old_undated_slips_are_baselines_and_future_bookings_stay_out(s):
    t = "period-old-record"
    prepared_settlement(s, t)
    successful(
        s,
        "settle",
        t,
        return_ref="R",
        destination="N",
        revision=3,
        rate="1.5",
        amendment={"memo": "legacy", "after": 3},
    )
    signed(s, t, "future", 4, 4, "2", day="2024-06-02")
    a, b = "2024-06-01", "2024-06-02"
    equal(history(s, t, a, b, 2).get("rows"), [], "not yet recorded original settlement")
    equal(periods(history(s, t, a, b, 3)), [(a, b, None, "1", "0", 3)], "original without an effective date")
    equal(periods(history(s, t, a, b, 4)), [(a, b, "legacy", "1.5", "5", 4)], "legacy slip known at 4")
    equal(
        periods(history(s, t, a, b, 5)),
        [(a, a, "legacy", "1.5", "5", 4), (b, b, "future", "2", "10", 5)],
        "dated slip starts on the inclusive boundary",
    )
    equal(
        request(s, "report", t, report="dock_asof", known=6, **{"from": a, "through": b}),
        (409, {"error": "stale_book"}),
        "future knowledge cannot be guessed",
    )


def temporal_cut_tracks_document_identity_even_when_the_rate_is_unchanged(s):
    t = "period-provenance"
    prepared_settlement(s, t)
    first = signed(s, t, "zero", 3, 3, "1.0", day="2024-04-04")
    equal(change(s, t, "zero", 3, 0, "1", day="2024-04-04"), (200, first), "same dated instruction reprint")
    equal(
        change(s, t, "zero", 3, 0, "1", day="2024-04-05"),
        (409, {"error": "amendment_conflict"}),
        "a different effective day changes the document",
    )
    signed(s, t, "zero-again", 4, 4, "1", day="2024-04-06")
    a, b = "2024-04-03", "2024-04-07"
    equal(
        periods(history(s, t, a, b, 5)),
        [
            (a, a, None, "1", "0", 3),
            ("2024-04-04", "2024-04-05", "zero", "1", "0", 4),
            ("2024-04-06", b, "zero-again", "1", "0", 5),
        ],
        "separate provenance periods at identical rates",
    )
    equal(
        periods(history(s, t, a, b, 4)),
        [(a, a, None, "1", "0", 3), ("2024-04-04", b, "zero", "1", "0", 4)],
        "later zero-value instruction was not yet known",
    )


def mark(seq, order="A", units=1, landed=None):
    return {"sequence": str(seq), "order": order, "units": units, "landed": landed or {"E": units}}


def segment(s, t, sheet, lo, hi, marks, device="机", station=0):
    return request(
        s,
        "offline-segment",
        t,
        device=device,
        sheet=sheet,
        first=str(lo),
        last=str(hi),
        marks=marks,
        station=station,
    )


def admitted(s, t, *args, **kwargs):
    status, body = segment(s, t, *args, **kwargs)
    equal(status, 200, f"signed segment {args[0]}: {body}")
    return body


def reconciliation(s, t, lo, hi, device="机"):
    return successful(
        s, "report", t, report="offline_reconciliation", device=device, first=str(lo), last=str(hi)
    )


def cut(s, t, name, lo, hi, device="机"):
    return request(s, "offline-seal", t, device=device, cut=name, first=str(lo), last=str(hi))


def fields(row, **wanted):
    for name, value in wanted.items():
        equal(row.get(name), value, "scanner reconciliation " + name)


def offline_interval_frontier_uses_closed_intervals_not_early_receipts(s):
    t = "interval-frontier"
    open_order(s, t, units=5)
    refund(s, t, "early", offline=scan("机", "4"))
    admitted(s, t, "right", 5, 9, [])
    admitted(s, t, "left", 1, 2, [])
    r = reconciliation(s, t, 1, 10)
    fields(
        r,
        through="2",
        gaps=[["3", "4"], ["10", "10"]],
        waiting=[],
        conflicts=[],
        matched=0,
        cleared_skips="7",
    )
    equal(cut(s, t, "C", 1, 10), (409, {"error": "scan_incomplete"}), "unfiled numbers on either side")
    admitted(s, t, "bridge", 3, 5, [mark(4)])
    admitted(s, t, "tail", 9, 10, [])
    fields(reconciliation(s, t, 1, 10), through="10", gaps=[], matched=1, cleared_skips="9")
    fields(
        successful(s, "offline-seal", t, device="机", cut="C", first="01", last="10"), cut="C", through="10"
    )


def offline_overlapping_whole_sheets_disagree_on_implicit_skips(s):
    t = "interval-overlap"
    open_order(s, t, units=3)
    first = admitted(s, t, "A", 2, 5, [mark(3)])
    equal(
        segment(s, t, "B", 4, 8, [mark(5), mark(6)]),
        (409, {"error": "scan_overlap"}),
        "marked item was a signed skip",
    )
    equal(
        segment(s, t, "B", 1, 4, []), (409, {"error": "scan_overlap"}), "missing item in the overlapping part"
    )
    fields(reconciliation(s, t, 1, 8), gaps=[["1", "1"], ["6", "8"]], waiting=["3"])
    accepted = admitted(s, t, "B", 4, 8, [mark(6)])
    equal(first["first"], "2", "first filing range")
    equal(admitted(s, t, "B", "004", "0008", [mark("0006")]), accepted, "normalized retransmission")
    equal(
        segment(s, t, "B", 4, 8, [mark(7)]),
        (409, {"error": "scan_manifest_conflict"}),
        "same filing identifier conflicts before overlap",
    )


def offline_source_return_and_actual_warehouse_proofs_identify_different_faults(s):
    t = "interval-proofs"
    open_order(s, t, units=6, stock={"E": 3, "W": 3, "N": 0})
    refund(s, t, "r2", offline=scan("机", "2"))
    refund(s, t, "r3", count=2, offline=scan("机", "3"))
    refund(s, t, "r5", offline=scan("机", "5"))
    refund(s, t, "r6", offline=scan("机", "6"))
    successful(s, "settle", t, return_ref="r6", destination="N", rate="1", revision=5)
    admitted(
        s,
        t,
        "paper",
        1,
        6,
        [
            mark(6, landed={"E": 1}),
            mark(3, units=2, landed={"E": 2}),
            mark(2, order="other", landed={"W": 1}),
            mark(1, landed={"W": 1}),
        ],
    )
    row = reconciliation(s, t, 1, 6)
    fields(
        row,
        through=None,
        gaps=[],
        waiting=["1"],
        matched=1,
        cleared_skips="1",
        conflicts=[
            {"sequence": "2", "reason": "receipt"},
            {"sequence": "3", "reason": "warehouse"},
            {"sequence": "5", "reason": "unlisted"},
        ],
    )
    fields(reconciliation(s, t, 6, 6), through="6", matched=1, conflicts=[])


def offline_sealed_handoff_keeps_the_first_proof_after_a_late_contradiction(s):
    t = "interval-frozen"
    open_order(s, t, units=4)
    refund(s, t, "r1", offline=scan("机", "11"))
    admitted(s, t, "closed", 10, 13, [mark(11)])
    status, first = cut(s, t, "上班", 10, 13)
    equal(status, 200, f"first acknowledged complete interval: {first}")
    fields(first, matched=1, through="13", cleared_skips="3")
    refund(s, t, "came-late", offline=scan("机", "12"))
    fields(
        reconciliation(s, t, 10, 13),
        through="11",
        conflicts=[{"sequence": "12", "reason": "unlisted"}],
        cleared_skips="2",
    )
    s.restart(1)
    equal(
        successful(s, "report", t, report="offline_reconciliation", device="机", cut="上班", station=1),
        first,
        "previously signed handoff",
    )
    equal(cut(s, t, "上班", 10, 13), (200, first), "same frozen receipt despite new live discrepancy")
    equal(cut(s, t, "上班", 10, 12), (409, {"error": "scan_manifest_conflict"}), "different range on old cut")


def offline_overlapping_contained_intervals_do_not_reopen_a_numeric_gap(s):
    t = "interval-long"
    open_order(s, t, units=2)
    begin = 10**25 - 4
    admitted(s, t, "outer", begin, begin + 19, [mark(begin + 7)])
    admitted(s, t, "nested", begin + 1, begin + 4, [])
    admitted(s, t, "right", begin + 24, begin + 30, [])
    row = reconciliation(s, t, begin - 1, begin + 30)
    fields(
        row,
        through=None,
        gaps=[[str(begin - 1), str(begin - 1)], [str(begin + 20), str(begin + 23)]],
        waiting=[str(begin + 7)],
        matched=0,
        cleared_skips="26",
    )
    refund(s, t, "joined", offline=scan("机", str(begin + 7)))
    clipped = reconciliation(s, t, begin + 1, begin + 25)
    fields(
        clipped,
        through=str(begin + 19),
        gaps=[[str(begin + 20), str(begin + 23)]],
        matched=1,
        cleared_skips="20",
    )


def offline_concurrent_overlapping_manifests_admit_one_complete_account(s):
    t = "interval-competing"
    open_order(s, t, units=3)

    def body(name, slot):
        return dict(tenant=t, device="机", sheet=name, first="1", last="3", marks=[mark(slot)])

    offers = [body("first", 1), body("second", 2)]
    packets = s.simultaneous([("offline-segment", p, "v3", i) for i, p in enumerate(offers)])
    equal(
        sorted(code for code, _ in packets),
        [200, 409],
        "one of two incompatible physical manifests is admitted",
    )
    failed = next(payload for code, payload in packets if code == 409)
    equal(failed, {"error": "scan_overlap"}, "the rejected manifest explains the overlap")
    winner = next(row for code, row in packets if code == 200)
    slot = winner["marks"][0]["sequence"]
    loser = "first" if winner["sheet"] == "second" else "second"
    admitted(s, t, loser, 1, 4, [mark(slot)])
    refund(s, t, "receipt", offline=scan("机", slot))
    fields(reconciliation(s, t, 1, 4), through="4", matched=1, cleared_skips="3", gaps=[], conflicts=[])
    other = reconciliation(s, t, 1, 4, device="机 ")
    fields(other, through=None, gaps=[["1", "4"]], matched=0)


CASES = (
    grid_requires_an_earlier_fee_to_yield_its_preferred_warehouse,
    grid_minimizes_exact_cost_before_considering_earlier_rows,
    grid_equal_cost_uses_codepoint_rows_and_dispatch_columns,
    grid_signed_raw_currency_keeps_neighboring_integers_before_row_rounding,
    grid_rejects_a_group_shortage_without_reserving_the_worksheet,
    grid_filing_remembers_proportions_across_return_and_reprint,
    temporal_late_instruction_does_not_overwrite_a_later_effective_date,
    temporal_same_day_annulment_reveals_the_prior_published_instruction,
    temporal_annulling_a_nonhead_leaves_posted_cash_but_reopens_earlier_days,
    temporal_filing_freezes_what_the_desk_knew_when_it_opened_the_packet,
    temporal_old_undated_slips_are_baselines_and_future_bookings_stay_out,
    temporal_cut_tracks_document_identity_even_when_the_rate_is_unchanged,
    offline_interval_frontier_uses_closed_intervals_not_early_receipts,
    offline_overlapping_whole_sheets_disagree_on_implicit_skips,
    offline_source_return_and_actual_warehouse_proofs_identify_different_faults,
    offline_sealed_handoff_keeps_the_first_proof_after_a_late_contradiction,
    offline_overlapping_contained_intervals_do_not_reopen_a_numeric_gap,
    offline_concurrent_overlapping_manifests_admit_one_complete_account,
)
