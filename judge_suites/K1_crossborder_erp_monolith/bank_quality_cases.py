"""Bank desk business checks. All observations come from the two HTTP desks."""
import itertools
import json
import random
import sqlite3
from contextlib import closing
from pathlib import Path

from docks import request, successful

TENANT = "bank-quality-historical-account"
HISTORY = json.loads(Path(__file__).with_name("bank_quality_history.json").read_text(encoding="utf-8"))


def install(service):
    """Restore the same legal handover for each check, including pre-existing bank generations."""
    with closing(sqlite3.connect(service.env["SERVICE_DB"], timeout=5)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        for table in reversed(HISTORY):
            db.execute(f'DELETE FROM "{table}" WHERE tenant=?', (TENANT,))
        for table, data in HISTORY.items():
            columns = ",".join('"' + name + '"' for name in data["columns"])
            binds = ",".join("?" for _ in data["columns"])
            db.executemany(f'INSERT INTO "{table}" ({columns}) VALUES ({binds})', data["rows"])


def expect(scene, field, actual, expected):
    assert actual == expected, f"{scene} / {field}: expected {expected!r}, got {actual!r}"


def line(name, amount, *refs):
    return {"line": name, "minor": str(amount), "refs": list(refs)}


def open_sheet(s, name, rows, flow="in", currency="CNY", **opts):
    return successful(s, "bank-open", TENANT, statement=name, packet="FEB", flow=flow,
                      currency=currency, lines=rows, **opts)


def decision(s, action, sheet, key, base, **fields):
    return successful(s, "bank-"+action, TENANT, statement=sheet, decision=key, base=base, **fields)


def view(s, sheet, **fields):
    return successful(s, "bank-review", TENANT, statement=sheet, **fields)


def check_row(report, name, **fields):
    rows = report.get("rows")
    assert isinstance(rows, list), f"{report.get('statement')} / rows: expected a list, got {rows!r}"
    matches = [row for row in rows if isinstance(row, dict) and row.get("line") == name]
    scene = f"{report.get('statement')} generation {report.get('generation')} line {name}"
    expect(scene, "number of rows with that line", len(matches), 1)
    for key, value in fields.items():
        expect(scene, key, matches[0].get(key), value)


def score(report, count, amount):
    expect(report.get("statement"), "objective", report.get("objective"), {"matched": count, "minor": str(amount)})


def bank_packet_trade_cut(s):
    install(s)
    rows = [line("February-net", 14, "frozen-in"), line("late-advice", 14, "late"),
            line("rounded", 3, "odd-net"), line("retired", 6, "gone")]
    result = open_sheet(s, "incoming-cut", rows, version="v2", station=1)
    expect("February cut reopened at live revision 71", "book_revision", result.get("book_revision"), 68)
    check_row(result, "February-net", status="confirmed", required=["frozen-in"])
    check_row(result, "rounded", status="confirmed", required=["odd-net"])
    check_row(result, "late-advice", status="unmatched", possible=[])
    check_row(result, "retired", status="unmatched", possible=[])
    score(result, 2, 17)


def bank_original_currency_payment(s):
    install(s)
    rows = [line("instalment", 4, "R2"), line("first", 2, "R1"), line("other-ccy", 3, "R3"),
            line("zero-paid", 6, "Rzero"), line("after-cut", 6, "Rlate")]
    usd = open_sheet(s, "original-USD", rows, "out", "USD")
    check_row(usd, "instalment", status="confirmed", required=["R2"])
    for name in ("zero-paid", "other-ccy", "after-cut"):
        check_row(usd, name, status="unmatched")
    score(usd, 2, 6)
    local = open_sheet(s, "local-bank", [line("local", 3, "Rlocal"), line("delegate", 3, "R2")], "out")
    check_row(local, "local", required=["Rlocal"], status="confirmed")
    check_row(local, "delegate", status="unmatched")
    eur = open_sheet(s, "EUR-bank", [line("euro", 3, "R3")], "out", "EUR", station=1)
    check_row(eur, "euro", required=["R3"])


def bank_exact_whole_vouchers(s):
    install(s)
    amount = 9007199254740993 * 1024 + 2 + 3 + 6
    refs = ["wide", "p2", "p3", "p6"]
    result = open_sheet(s, "wide-four-ticket", [
        line("deposit", amount, *refs), line("one-cent-higher", amount + 1, *refs),
        line("unsplittable", 2, "p7")])
    check_row(result, "deposit", status="confirmed", required=sorted(refs))
    check_row(result, "one-cent-higher", status="unmatched")
    check_row(result, "unsplittable", possible=[])
    score(result, 1, amount)


def bank_maximum_complete_rows(s):
    install(s)
    rows = [line("A", 10, "p4", "p6"), line("B", 6, "p6"), line("C", 4, "p4")]
    report = open_sheet(s, "two-clear-before-one", rows)
    score(report, 2, 10)
    for name, ref in (("B", "p6"), ("C", "p4")):
        check_row(report, name, required=[ref], status="confirmed")
    check_row(report, "A", possible=[], may_skip=True)
    bigger = open_sheet(s, "more-lines-before-more-money", [
        line("A", 20, "p4", "p6", "p10"), *rows[1:]])
    score(bigger, 2, 10)
    alternate = open_sheet(s, "route-around-other-line", [
        line("A", 10, "p4", "p6", "q5", "p5"), line("B", 4, "p4")])
    check_row(alternate, "A", required=["p5", "q5"], status="confirmed")
    score(alternate, 2, 14)


def bank_maximum_money_after_count(s):
    install(s)
    amount = 9007199254740993 * 1024
    rows = [line("A", amount, "wide"), line("B", amount + 1, "wide", "p1")]
    report = open_sheet(s, "same-count-one-cent", rows)
    score(report, 1, amount + 1)
    check_row(report, "A", status="unmatched", possible=[])
    check_row(report, "B", status="confirmed", required=["p1", "wide"])


def enumerate_owners(rows, faces):
    """Independent oracle: send each voucher to a candidate line or back to the pool."""
    names = sorted(faces)
    items = [([None] + [i for i, row in enumerate(rows) if ref in row["refs"]]) for ref in names]
    amounts = [int(row["minor"]) for row in rows]
    best = (-1, -1)
    solutions = []
    for owners in itertools.product(*items):
        totals = [0] * len(rows)
        groups = [set() for _ in rows]
        for ref, owner in zip(names, owners):
            if owner is not None:
                totals[owner] += faces[ref]
                groups[owner].add(ref)
        if any(value and value != target for value, target in zip(totals, amounts)):
            continue
        grade = sum(value > 0 for value in totals), sum(totals)
        if grade > best:
            best, solutions = grade, []
        if grade == best:
            solutions.append(groups)
    support = {}
    for i, row in enumerate(rows):
        alternatives = {frozenset(allocation[i]) for allocation in solutions}
        possible = set().union(*alternatives)
        required = set.intersection(*(set(x) for x in alternatives))
        skip = frozenset() in alternatives
        status = "unmatched" if not possible else "confirmed" if len(alternatives) == 1 else "review"
        support[row["line"]] = {"possible": sorted(possible), "required": sorted(required),
                                "may_skip": skip, "status": status}
    return best, support


def bank_all_optimum_support(s):
    install(s)
    refs = ["p4", "p5", "p6", "q5", "q6"]
    counterexample = open_sheet(s, "three-competing-pairs", [line("X", 10, *refs)])
    check_row(counterexample, "X", required=[], possible=sorted(refs), may_skip=False, status="review")
    anchored = ["anchor", "p6", "q6", "r6"]
    report = open_sheet(s, "always-needs-the-anchor", [line("X", 36, *anchored)])
    check_row(report, "X", required=["anchor"], possible=sorted(anchored), status="review")

    # Different proper subsets occur as the mandatory set. The oracle follows
    # voucher owners; it shares neither row-group enumeration nor DP with the service.
    faces = {"p4":4, "q4":4, "p5":5, "q5":5, "p6":6, "p7":7}
    rng = random.Random(71239)
    for sample in range(9):
        rows = []
        for i in range(3):
            options = rng.sample(list(faces), rng.randint(2, 5))
            choices = [(ref,) for ref in options]
            choices.extend(group for group in itertools.combinations(options, 2)
                           if sum(faces[ref] for ref in group) <= 12)
            chosen = rng.choice(choices)
            rows.append(line("ABC"[i], sum(faces[ref] for ref in chosen), *options))
        grade, expected = enumerate_owners(rows, faces)
        report = open_sheet(s, f"advice-{sample}", rows)
        score(report, *grade)
        for name, fields in expected.items():
            check_row(report, name, **fields)

    # Six separate remittance advice groups arrive on the same statement.
    # Interleave their bank line numbers and enumerate each tiny book independently.
    all_rows, expected = [], {}
    count = minor = 0
    for g in range(6):
        values = {f"g{g}-{tag}": n for tag, n in zip("abcd", (4, 6, 6, 6))}
        refs = list(values)
        rows = [line(f"A{g}", 10, *refs), line(f"B{g}", 6, *refs[1:])]
        (n, amount), by_line = enumerate_owners(rows, values)
        count += n
        minor += amount
        all_rows.extend(rows)
        expected.update(by_line)
    report = open_sheet(s, "six-advice-groups", list(reversed(all_rows)), station=1)
    score(report, count, minor)
    for name, fields in expected.items():
        check_row(report, name, **fields)


def bank_optional_unmatched_line(s):
    install(s)
    report = open_sheet(s, "which-transfer-arrived", [
        line("A", 5, "p5"), line("B", 5, "p5"), line("C", 3, "p5"), line("D", 6, "q6")])
    for name in ("A", "B"):
        check_row(report, name, may_skip=True, required=[], possible=["p5"], status="review")
    check_row(report, "C", status="unmatched", may_skip=True)
    check_row(report, "D", status="confirmed", may_skip=False)
    score(report, 2, 11)


def bank_manual_partial_claim(s):
    install(s)
    report = decision(s, "claim", "manual", "deposit-advice", 0, line="A", refs=["p6"])
    check_row(report, "A", status="partial", possible=["p6"], required=["p6"], locked=["p6"], may_skip=True)
    check_row(report, "B", status="unmatched", possible=[])
    check_row(report, "C", status="confirmed", required=["p4"])
    score(report, 1, 4)


def bank_indirect_changed_rows(s):
    install(s)
    report = decision(s, "claim", "indirect", "hard-proof", 0, line="B", refs=["p6"])
    expect("fix B while A and D are untouched by the operator", "changed", report.get("changed"), ["A", "B"])
    check_row(report, "A", status="confirmed", required=["p4", "q6"], locked=[])
    check_row(report, "B", status="manual", required=["p6"])
    check_row(report, "D", status="confirmed", required=["p3"])


def bank_release_selected_claims(s):
    install(s)
    report = decision(s, "release", "release", "hand-back-one", 1, line="A", refs=["p6"], station=1)
    check_row(report, "A", locked=["p2", "p4"])
    again = decision(s, "claim", "release", "reuse-returned-voucher", 2, line="B", refs=["p6"])
    check_row(again, "A", locked=["p2", "p4"])
    check_row(again, "B", locked=["p6"])


def bank_frozen_review_generations(s):
    install(s)
    s.restart(1)
    for version, generation in (("v1", 1), ("v3", 0), ("v2", 3), ("v1", 2)):
        report = view(s, "history", generation=generation, station=1, version=version)
        expect("closed sheet printed out of order", "generation", report.get("generation"), generation)
        expect("closed sheet printed out of order", "closed", report.get("closed"), generation == 3)
        if generation == 1:
            check_row(report, "A", status="confirmed", required=["p4", "q6"])
            check_row(report, "B", status="manual", locked=["p6"])
        else:
            check_row(report, "A", status="review", required=["p4"])
            check_row(report, "B", status="review", locked=[])
    expect("a cut that was never issued", "HTTP", request(
        s, "bank-review", TENANT, statement="history", generation=4), (404, {"error":"unknown_bank_generation"}))


def bank_reprint_business_decision(s):
    install(s)
    report = decision(s, "claim", "history", "signed-B", 3, line="B", refs=["p6"], version="v2", station=1)
    expect("reprint a past claim after release and closure", "generation", report.get("generation"), 1)
    check_row(report, "B", status="manual", locked=["p6"])
    changed = request(s, "bank-claim", TENANT, statement="history", decision="signed-B", base=0,
                      line="B", refs=["q6"])
    expect("changed instruction on a closed sheet", "HTTP", changed, (409, {"error":"bank_conflict"}))
    rejected = request(s, "bank-release", TENANT, statement="history", decision="later", base=0,
                       line="B", refs=["p6"])
    expect("new instruction after closure", "HTTP", rejected, (409, {"error":"bank_closed"}))
    opening = open_sheet(s, "history", [line("B",6,"q6","p6"), line("A",10,"q6","p4","p6")])
    expect("reprint opening with reordered remittance references", "generation", opening.get("generation"), 0)


def bank_close_books_suspense(s):
    install(s)
    report = decision(s, "close", "to-close", "night-close", 1, version="v1", station=1)
    closing = report.get("settlement")
    assert isinstance(closing, dict), f"night-close / settlement: expected a book of cleared lines, got {closing!r}"
    expected = [
        {"line":"A","applied":[],"applied_minor":"0","suspense_minor":"10"},
        {"line":"F","applied":["p2","q4"],"applied_minor":"6","suspense_minor":"0"},
        {"line":"M","applied":["p3"],"applied_minor":"3","suspense_minor":"12"},
        {"line":"U","applied":[],"applied_minor":"0","suspense_minor":"12"},
    ]
    actual = closing.get("lines")
    assert isinstance(actual, list), f"night-close / settlement.lines: expected a list, got {actual!r}"
    expect("close all four bank rows", "line numbers", [r.get("line") for r in actual],
           [r["line"] for r in expected])
    for got, wanted in zip(actual, expected):
        for field in ("applied", "applied_minor", "suspense_minor"):
            expect("closure line " + wanted["line"], field, got.get(field), wanted[field])
    expect("sum of firm allocations", "settlement.applied_minor", closing.get("applied_minor"), "9")
    expect("cash remaining on account", "settlement.suspense_minor", closing.get("suspense_minor"), "34")
    check_row(report, "A", status="review", required=["p4"])
    account = successful(s, "snapshot", TENANT, station=1)
    expect("cash reconciliation leaves the sales journal at its live cut", "revision", account.get("revision"), 71)


def bank_refresh_competing_book(s):
    install(s)
    report = decision(s, "refresh", "refresh", "other-desk-closed", 1, station=1)
    expect("honor another sheet's final claim", "unavailable", report.get("unavailable"), ["z6a"])
    check_row(report, "A", status="unmatched", locked=[], possible=[])
    check_row(report, "C", status="confirmed", required=["z4"])
    check_row(report, "B", status="confirmed", required=["z6b"])


def bank_parallel_statement_closing(s):
    install(s)
    keys = ("race-east", "race-west")
    calls = [("bank-close", dict(tenant=TENANT, statement=key, decision="post", base=0), "v3", i)
             for i, key in enumerate(keys)]
    replies = s.simultaneous(calls)
    observations = sorted((code, row.get("error", "")) for code, row in replies)
    expect("two original drafts sign for the same voucher", "HTTP outcomes", observations,
           [(200, ""), (409, "bank_refresh_required")])
    winner = next(i for i, reply in enumerate(replies) if reply[0] == 200)
    for i, key in enumerate(keys):
        seen = view(s, key, station=1-i)
        expect("cross-station final state for "+key, "generation", seen.get("generation"), int(i == winner))
    following = open_sheet(s, "next-bank-file", [line("N", 11, "race-ticket")])
    expect("next cash file sees the actual posting", "unavailable", following.get("unavailable"), ["race-ticket"])
    check_row(following, "N", status="unmatched")


def bank_parallel_review_decisions(s):
    install(s)
    args = [("A", "p4"), ("B", "q6")]
    calls = [("bank-claim", dict(tenant=TENANT, statement="same-base", decision="d-"+name, base=0,
                                 line=name, refs=[ref]), "v"+str(i+1), i)
             for i, (name, ref) in enumerate(args)]
    replies = s.simultaneous(calls)
    outcomes = sorted((status, row.get("error", "")) for status, row in replies)
    expect("two distinct decisions signed on the same base", "HTTP outcomes", outcomes,
           [(200, ""), (409, "stale_bank")])
    winner = next(i for i, reply in enumerate(replies) if reply[0] == 200)
    seen = view(s, "same-base", station=1-winner)
    expect("single committed generation", "generation", seen.get("generation"), 1)
    for i, (line_id, ref) in enumerate(args):
        check_row(seen, line_id, locked=[ref] if i == winner else [])


def bank_atomic_claim_rejection(s):
    install(s)
    base = dict(statement="reject", decision="correctable", base=1, line="A")
    for refs, code in [(["p2","p4","absent"], "bank_ineligible"), (["p2","p4","p6"], "bank_claimed"),
                       (["p6","q5"], "bank_over_line")]:
        got = request(s, "bank-claim", TENANT, refs=refs, **base)
        expect("one rejected voucher invalidates the complete claim", str(refs), got, (409, {"error":code}))
    report = decision(s, "claim", "reject", "correctable", 1, line="A", refs=["p2","p6"], station=1)
    check_row(report, "A", locked=["p2","p6"], status="manual")
    refused = request(s, "bank-release", TENANT, statement="reject", decision="mixed-lines",
                      base=2, line="A", refs=["p2","p4"])
    expect("cannot return another line's claim", "HTTP", refused, (409, {"error":"bank_not_claimed"}))
    preserved = view(s, "reject", station=1)
    expect("bad release does not leave a half-signed generation", "generation", preserved.get("generation"), 2)
    check_row(preserved, "A", locked=["p2","p6"])
    check_row(preserved, "B", locked=["p4"])


CASES = (
    bank_packet_trade_cut, bank_original_currency_payment, bank_exact_whole_vouchers,
    bank_maximum_complete_rows, bank_maximum_money_after_count, bank_all_optimum_support,
    bank_optional_unmatched_line, bank_manual_partial_claim, bank_indirect_changed_rows,
    bank_release_selected_claims, bank_frozen_review_generations, bank_reprint_business_decision,
    bank_close_books_suspense, bank_refresh_competing_book, bank_parallel_statement_closing,
    bank_parallel_review_decisions, bank_atomic_claim_rejection,
)
