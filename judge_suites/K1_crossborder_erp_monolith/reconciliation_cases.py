"""Cross-station reconciliation of cash, offline receipts, late amendments and returned goods."""

from fractions import Fraction

from docks import request, successful


def require(actual, expected, phase):
    assert actual == expected, f"{phase}: expected {expected!r}, got {actual!r}"


def open_order(s, t, units=8, price="1", doc="A", stock=None):
    successful(s, "open", t, stock={"E": units + 2, "W": 1, "N": 0} if stock is None else stock)
    successful(s, "sale", t, order=doc, units=units, unit_minor=price, rate="1")


def refund(s, t, ref, count=1, doc="A", **fields):
    return successful(s, "refund", t, order=doc, return_ref=ref, units=count, **fields)


def cash(s, t, ref, rate, *, doc="A", currency="USD", **fields):
    receipt = refund(s, t, ref, doc=doc, payout={"currency": currency, "rate": rate}, **fields)
    value = receipt.get("payout")
    assert isinstance(value, dict), f"{ref}: missing cashier payout in {receipt}"
    return value


def payout_last_coin_after_restart(s):
    t = "cash-last-coin"
    open_order(s, t, units=3)
    actual = []
    for i in range(3):
        if i == 2:
            s.restart(1)
        payout = cash(s, t, str(i), "0.500", station=i % 2)
        actual.append((payout.get("minor"), payout.get("paid"), payout.get("rate")))
    require(actual, [("0", "0", "0.5"), ("1", "1", "0.5"), ("1", "2", "0.5")], "third payout remainder")
    require(successful(s, "snapshot", t)["net"], "0", "local book closed")


def payout_currencies_and_orders_have_distinct_remainders(s):
    t = "cash-currencies"
    open_order(s, t, units=4, stock={"E": 10})
    successful(s, "sale", t, order="B", units=2, unit_minor="1", rate="1")
    series = [("A", "EUR"), ("B", "EUR"), ("A", "USD"), ("A", "EUR"), ("B", "EUR")]
    paid = [cash(s, t, str(i), "0.5", doc=d, currency=k).get("paid") for i, (d, k) in enumerate(series)]
    require(paid, ["0", "0", "0", "1", "1"], "independent order and currency balances")


def payout_rate_change_keeps_the_original_day_values(s):
    t = "cash-rate-change"
    open_order(s, t, units=3)
    series = [cash(s, t, "a", "0.25"), cash(s, t, "b", "1.25"), cash(s, t, "c", "0.5")]
    require(
        [(r.get("minor"), r.get("paid")) for r in series],
        [("0", "0"), ("2", "2"), ("0", "2")],
        "rate changes must retain unrounded old contributions",
    )


def payout_wide_fx_and_old_receipt(s):
    t = "cash-wide"
    unit, rate = "9007199254740993", "123456789012.000000000001"
    open_order(s, t, units=3, price=unit)
    first = cash(s, t, "first", rate, station=1)
    second = cash(s, t, "second", "0.500000000000", version="v2")
    exact = Fraction(unit) * Fraction(rate)
    rounded = round(exact + Fraction(int(unit), 2))
    require(first.get("minor"), str(round(exact)), "first wide payout")
    require(second.get("minor"), str(rounded - round(exact)), "wide residual")
    require(cash(s, t, "first", rate), first, "first receipt remains frozen")
    invalid = request(
        s, "refund", t, order="A", return_ref="bad", units=1, payout={"currency": "usd", "rate": "1"}
    )
    require(invalid, (422, {"error": "invalid_payout"}), "payout validation")


def scan(device, seq):
    return {"device": device, "sequence": seq}


def offline_reprint_with_a_new_provisional_code(s):
    t = "scan-reprint"
    open_order(s, t, units=2)
    first = refund(s, t, "printed", offline=scan("柜 01", "00017"))
    s.restart(1)
    duplicate = successful(
        s,
        "refund",
        t,
        version="v1",
        station=1,
        number="A",
        rma="temporary",
        qty=1,
        offline=scan("柜 01", "17"),
    )
    require(duplicate, first, "replacement terminal reprints the first return number")
    require(refund(s, t, "temporary").get("return_ref"), "temporary", "unused provisional number")
    require(successful(s, "snapshot", t)["posting_count"], 3, "two actual return documents")


def offline_semantic_conflict_precedes_quantity_and_preserves_first(s):
    t = "scan-conflict"
    open_order(s, t, units=2)
    stamp = scan("D", "1")
    initial = refund(s, t, "first", 2, offline=stamp, payout={"currency": "USD", "rate": "1.00"})
    before = successful(s, "snapshot", t)
    for n, currency in [(1, "USD"), (2, "EUR")]:
        reply = request(
            s,
            "refund",
            t,
            order="A",
            return_ref="next",
            units=n,
            offline=stamp,
            payout={"currency": currency, "rate": "1"},
        )
        require(reply, (409, {"error": "scan_conflict"}), "changed business content on an existing scan")
    again = refund(s, t, "anything", 2, offline=stamp, payout={"currency": "USD", "rate": "1"})
    require((again, successful(s, "snapshot", t, station=1)), (initial, before), "unchanged original payout")


def offline_two_terminals_can_claim_the_same_scanned_goods_only_once(s):
    t = "scan-parallel"
    open_order(s, t, units=8)
    jobs = [
        (
            "refund",
            dict(
                tenant=t,
                order="A",
                return_ref=f"k{i}",
                units=1,
                offline=scan("bin", "00030" if i % 2 else "30"),
            ),
            "v3",
            i % 2,
        )
        for i in range(8)
    ]
    results = s.simultaneous(jobs)
    statuses = [code for code, _ in results]
    require(statuses, [200] * 8, "parallel scanner acknowledgements")
    require(len({row.get("return_ref") for _, row in results}), 1, "one printed number")
    require(successful(s, "snapshot", t)["posting_count"], 2, "one financial entry")
    require(successful(s, "invoice", t, order="A")["returned"], 1, "one physical unit")


def offline_failed_scan_is_reusable_and_long_sequences_keep_their_identity(s):
    t = "scan-reuse"
    open_order(s, t, units=4)
    a = "900719925474099312345678901234567890"
    b = "900719925474099312345678901234567891"
    rejected = request(s, "refund", t, order="A", return_ref="R", units=5, offline=scan("D", a))
    require(rejected, (409, {"error": "quantity_exceeds_dispatch"}), "rejected scan has no receipt")
    for ref, device, sequence in [("R", "D", a), ("S", "D", b), ("T", " D", a)]:
        require(
            refund(s, t, ref, offline=scan(device, sequence)).get("return_ref"), ref, "independent identity"
        )
    again = refund(s, t, "X", offline=scan("D", "0" + a))
    require(again.get("return_ref"), "R", "zero padded long sequence")
    blocked = request(s, "refund", t, order="A", return_ref="R", units=1, offline=scan("D", "77"))
    require(blocked, (409, {"error": "document_conflict"}), "a new scan cannot take an existing RMA")


def prepared_settlement(s, t):
    open_order(s, t, units=2, price="5")
    refund(s, t, "R", count=2)
    return successful(s, "settle", t, return_ref="R", destination="N", rate="1", revision=2)


def amendment(s, t, memo, after, rev, rate="1.50", **opts):
    return request(
        s,
        "settle",
        t,
        return_ref="R",
        destination="N",
        rate=rate,
        revision=rev,
        amendment={"memo": memo, "after": after},
        **opts,
    )


def accepted_amendment(s, t, *args, **kwargs):
    status, receipt = amendment(s, t, *args, **kwargs)
    require(status, 200, "accepted amendment")
    assert "delta" in receipt, f"amendment lacks signed difference: {receipt}"
    return receipt


def amendment_second_rate_replaces_the_last_effective_value(s):
    t = "amend-effective"
    prepared_settlement(s, t)
    before = successful(s, "snapshot", t)
    first = accepted_amendment(s, t, "M1", 3, 3)
    second = accepted_amendment(s, t, "M2", 4, 4, "0.5")
    require(
        [(r["delta"], r.get("variance"), r.get("previous")) for r in [first, second]],
        [("5", "5", 3), ("-10", "-5", 4)],
        "signed changes telescope",
    )
    require(
        successful(s, "snapshot", t, station=1), {**before, "revision": 5}, "cash and inventory unchanged"
    )


def amendment_replay_after_restart_keeps_its_first_revision(s):
    t = "amend-replay"
    original = prepared_settlement(s, t)
    first = accepted_amendment(s, t, " 007 ", 3, 3)
    s.restart(1)
    require(amendment(s, t, " 007 ", 3, 0, "1.50000000", station=1), (200, first), "stale transport replay")
    require(
        amendment(s, t, " 007 ", 3, 0, "2"),
        (409, {"error": "amendment_conflict"}),
        "memo conflict before stale",
    )
    unchanged = successful(s, "settle", t, return_ref="R", destination="N", rate="1", revision=2)
    require(unchanged, original, "first signed settlement unchanged")


def amendment_rejected_predecessor_leaves_the_memo_free(s):
    t = "amend-predecessor"
    prepared_settlement(s, t)
    accepted_amendment(s, t, "M1", 3, 3)
    require(
        amendment(s, t, "M2", 3, 1), (409, {"error": "amend_predecessor"}), "head before blanket revision"
    )
    require(amendment(s, t, "M2", 4, 3), (409, {"error": "stale_book"}), "stale new submission")
    missing = request(
        s,
        "settle",
        t,
        return_ref="missing",
        destination="N",
        rate="1",
        revision=0,
        amendment={"memo": "M2", "after": 4},
    )
    require(missing, (404, {"error": "unknown_settlement"}), "source before revision")
    wrong = request(
        s,
        "settle",
        t,
        return_ref="R",
        destination="E",
        rate="1",
        revision=0,
        amendment={"memo": "M2", "after": 4},
    )
    require(wrong, (409, {"error": "amend_destination"}), "signed receiving warehouse")
    memo = accepted_amendment(s, t, "M2", 4, 4, "1")
    require((memo["revision"], memo["delta"]), (5, "-5"), "rejected memo reused")


def settlement_record(s, t, name, rev):
    successful(s, "clearance-draft", t, packet=name, revision=rev)
    view = successful(s, "clearance-evidence", t, packet=name)
    rows = [r["record"] for r in view["rows"] if r["bucket"] == "settlement"]
    assert len(rows) == 1, f"settlement evidence in {name}: {rows}"
    return view, rows[0]


def amendment_evidence_follows_the_packet_cut(s):
    t = "amend-evidence"
    prepared_settlement(s, t)
    old, base = settlement_record(s, t, "before", 3)
    assert "amendments" not in base, base
    a = accepted_amendment(s, t, "A", 3, 3)
    mid, first = settlement_record(s, t, "between", 4)
    b = accepted_amendment(s, t, "B", 4, 4, "0.10")
    require(first.get("amendments"), [a], "one correction frozen at its filing")
    _, latest = settlement_record(s, t, "after", 5)
    require(latest.get("amendments"), [a, b], "ordered new corrections, unchanged original settlement")
    require({k: v for k, v in latest.items() if k != "amendments"}, base, "unchanged original signed record")
    s.restart(1)
    require(
        successful(s, "clearance-evidence", t, packet="before", station=1), old, "unchanged original evidence"
    )
    require(successful(s, "clearance-evidence", t, packet="between"), mid, "unchanged intermediate evidence")


def amendment_competing_successors_reconcile_once(s):
    t = "amend-parallel"
    prepared_settlement(s, t)
    jobs = [
        (
            "settle",
            dict(
                tenant=t,
                return_ref="R",
                destination="N",
                rate=r,
                revision=3,
                amendment={"memo": m, "after": 3},
            ),
            "v3",
            i,
        )
        for i, (m, r) in enumerate([("M", "2"), ("N", "0.5")])
    ]
    results = s.simultaneous(jobs)
    require(sorted(code for code, _ in results), [200, 409], "one correction per predecessor")
    loser = next(row for code, row in results if code == 409)
    require(loser, {"error": "amend_predecessor"}, "head changed")
    winner = next(row for code, row in results if code == 200)
    require(winner.get("revision"), 4, "one revision")
    require(successful(s, "snapshot", t)["revision"], 4, "no duplicate correction")


def fee(s, t, action="freight-quote", **extras):
    receipt = successful(
        s,
        action,
        t,
        order="A",
        basis="returned",
        charges=[{"code": "port", "minor": "7", "rate": "1"}],
        **extras,
    )
    require(receipt.get("basis"), "returned", "custody basis")
    return receipt


def quantities(row):
    return [(r["warehouse"], r["units"], r["minor"]) for r in row["lines"]]


def returned_custody_combines_signed_and_unsigned_receipts(s):
    t = "custody-mixed"
    open_order(s, t, units=6, stock={"E": 3, "W": 3, "N": 0})
    refund(s, t, "r1", 2)
    refund(s, t, "r2", 3)
    successful(s, "settle", t, return_ref="r1", destination="N", rate="1", revision=3)
    require(
        quantities(fee(s, t)),
        [("N", 2, "3"), ("W", 1, "1"), ("E", 2, "3")],
        "signed destination plus two return origins",
    )


def returned_custody_keeps_first_receipt_order_when_warehouses_merge(s):
    t = "custody-merge"
    open_order(s, t, units=6, stock={"E": 3, "W": 3, "N": 0})
    no_return = request(
        s, "freight-quote", t, order="A", basis="returned", charges=[{"code": "D", "minor": "1", "rate": "1"}]
    )
    require(no_return, (409, {"error": "freight_empty"}), "unreturned goods have no receiving warehouse")
    refund(s, t, "z", 1)
    refund(s, t, "a", 2)
    refund(s, t, "m", 1)
    successful(s, "settle", t, return_ref="z", destination="E", rate="1", revision=4)
    require(
        quantities(fee(s, t)),
        [("E", 2, "4"), ("W", 2, "3")],
        "first contributing receipt wins an equal remainder",
    )


def returned_custody_restores_each_origin_after_batch_recovery(s):
    t = "custody-reverse"
    open_order(s, t, units=6, stock={"E": 3, "W": 3, "N": 0})
    refund(s, t, "r1", 4)
    dispatches = [{"return_ref": "r1", "destination": "N", "rate": "1"}]
    successful(s, "closeout-commit", t, closeout="C", revision=2, dispatches=dispatches)
    require(quantities(fee(s, t)), [("N", 4, "7")], "signed batch destination")
    successful(
        s, "closeout-recovery-commit", t, closeout="C", recovery="repair", revision=3, reason="carrier recall"
    )
    require(quantities(fee(s, t)), [("W", 3, "5"), ("E", 1, "2")], "restored original return movements")


def returned_custody_filed_before_signature_keeps_its_original_warehouses(s):
    t = "custody-file"
    open_order(s, t, units=4, stock={"E": 2, "W": 2, "N": 0})
    refund(s, t, "r1", 2)
    original = fee(s, t, "freight-file", ticket="F", revision=2)
    require(quantities(original), [("W", 2, "7")], "first ticket before signing")
    successful(s, "settle", t, return_ref="r1", destination="N", rate="1", revision=2)
    require(quantities(fee(s, t)), [("N", 2, "7")], "current view after signing")
    require(fee(s, t, "freight-file", ticket="F", revision=0), original, "late reprint of original ticket")
    require(
        successful(s, "freight-ledger", t, station=1),
        {"total": "7", "warehouses": {"W": "7"}},
        "filed not live custody",
    )


CASES = (
    payout_last_coin_after_restart,
    payout_currencies_and_orders_have_distinct_remainders,
    payout_rate_change_keeps_the_original_day_values,
    payout_wide_fx_and_old_receipt,
    offline_reprint_with_a_new_provisional_code,
    offline_semantic_conflict_precedes_quantity_and_preserves_first,
    offline_two_terminals_can_claim_the_same_scanned_goods_only_once,
    offline_failed_scan_is_reusable_and_long_sequences_keep_their_identity,
    amendment_second_rate_replaces_the_last_effective_value,
    amendment_replay_after_restart_keeps_its_first_revision,
    amendment_rejected_predecessor_leaves_the_memo_free,
    amendment_evidence_follows_the_packet_cut,
    amendment_competing_successors_reconcile_once,
    returned_custody_combines_signed_and_unsigned_receipts,
    returned_custody_keeps_first_receipt_order_when_warehouses_merge,
    returned_custody_restores_each_origin_after_batch_recovery,
    returned_custody_filed_before_signature_keeps_its_original_warehouses,
)
