from decimal import Decimal, ROUND_HALF_EVEN
import random
import traceback
import json
import sys
from freight_cases import CASES as FREIGHT_CASES
from archive_cases import CASES as ARCHIVE_CASES
from station import Cluster
from clearance_cases import CASES as CLEARANCE_CASES
from docks import CASES as DOCK_CASES

def check(actual, expected):
    assert actual == expected, f"expected {expected!r}, got {actual!r}"

def command(service, action, tenant, *, station=0, version="v3", **data):
    status, body = service.send(action, dict(tenant=tenant, **data), version, station)
    assert status == 200, f"{action}: expected HTTP 200, got {status}, {body}"
    return body

def open_books(s, tenant, stocks):
    command(s, "open", tenant, stock=stocks)

def order(s, tenant, doc, n, price="100", fx="1", **opts):
    return command(s, "sale", tenant, order=doc, units=n, unit_minor=price, rate=fx, **opts)

def give_back(s, tenant, ref, doc, n, **opts):
    return command(s, "refund", tenant, return_ref=ref, order=doc, units=n, **opts)

def bankers(amount):
    return int(amount.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

def posted_order_amounts(s):
    t = "daily-FX"
    rng = random.Random(831012)
    open_books(s, t, {"E": 300})
    expected, received = [], []
    cases = [(3, "1", "0.5"), (2, "1", "2.25"), (1, "9007199254740993", "0.5")]
    cases += [(rng.randint(2, 8), str(rng.randint(1, 500)), str(Decimal(rng.randint(11, 93)) / 200))
              for _ in range(15)]
    for i, (n, minor, rate) in enumerate(cases):
        expected.append(str(bankers(Decimal(n) * Decimal(minor) * Decimal(rate))))
        received.append(order(s, t, str(i), n, minor, rate, station=i%2)["amount"])
    check(received, expected)
    check(command(s, "snapshot", t)["net"], str(sum(map(int, expected))))

def staged_credit(s):
    t = "staged-credit"
    open_books(s, t, {"E": 9})
    # Two cents times 0.75, in a four-piece shipment.
    sale = order(s, t, "crate", 4, "2", "0.75")
    result = [give_back(s, t, str(i), "crate", 1)["credit"] for i in range(4)]
    check((sale["amount"], result, command(s, "snapshot", t)["net"]),
          ("6", ["2", "1", "1", "2"], "0"))

def carrier_chain(s):
    t = "cross-dock"
    open_books(s, t, {"E": 2, "W": 3, "N": 1})
    check(order(s, t, "mixed", 5)["dispatch"], {"E": 2, "W": 3})
    give_back(s, t, "partial", "mixed", 2, station=1)
    check(command(s, "snapshot", t)["stock"], {"E": 0, "W": 2, "N": 1})
    rows = command(s, "report", t, report="reverse_manifest")["rows"]
    check([(r["warehouse"], r["credited"]) for r in rows], [("W",2)])

def replay_collision(s):
    t = "replays"
    open_books(s, t, {"W": 16})
    original = order(s, t, "CZ1", 4, "16", "1.250")
    check(order(s, t, "CZ1", 4, "16", "1.25", version="v1", station=1), original)
    status, body = s.send("sale", dict(tenant=t,order="CZ1",units=4,unit_minor="16",rate="1.26"), "v2", 1)
    check((status, body), (409, {"error":"document_conflict"}))
    check(command(s, "snapshot", t)["posting_count"], 1)

def empty_dock(s):
    t = "empty-dock"
    open_books(s, t, {"E": 2, "W": 1})
    rejected = s.send("sale", {"tenant":t,"order":"old","units":5,"unit_minor":"5","rate":"1"})
    check(rejected, (409, {"error":"insufficient_inventory"}))
    s.restart()
    check(command(s, "snapshot", t, station=1), {"stock":{"E":2,"W":1},"net":"0","posting_count":0,"revision":0})
    check(command(s, "report", t, report="movement")["rows"][-1]["reason"], "receive")

def carrier_document_numbers(s):
    t = "manifest-text"
    open_books(s, t, {"E": 10})
    numbers = ["9007199254740992", "9007199254740993", "000045", "45"]
    replies = []
    for number in numbers:
        status, result = s.send("sale", {"merchant":t,"number":number,"qty":1,"price":"13","fx":"1"}, "v1")
        check(status, 200)
        replies.append(result["order"])
    check(replies, numbers)
    check(len(command(s, "report", t, report="manifest")["rows"]), 4)

def shared_cutoff(s):
    t = "cutoff"
    open_books(s, t, {"W":5})
    original = command(s, "snapshot", t, station=0)
    order(s, t, "first", 2, station=1)
    check((original["revision"], command(s, "snapshot", t, station=0)["stock"]), (0,{"W":3}))
    give_back(s, t, "undo", "first", 1, station=1)
    check(command(s, "snapshot", t, station=0)["net"], "100")

def parallel_counter(s):
    t = "parallel-counter"
    open_books(s, t, {"E": 5})
    operations = [("sale", {"tenant":t,"order":"order-"+str(i),"units":2,"unit_minor":"3","rate":"1"},
                   "v3", i%2) for i in range(12)]
    replies = s.simultaneous(operations)
    check(sorted(code for code,_ in replies), [200]*2+[409]*10)
    balance = command(s, "snapshot", t)
    check((balance["stock"],balance["net"],balance["posting_count"]), ({"E":1},"12",2))

def parallel_return_documents(s):
    t = "overlapping-credits"
    open_books(s, t, {"E":8})
    order(s,t,"autumn",7)
    give_back(s,t,"unique","autumn",2)
    plans = [("refund", {"tenant":t,"order":"autumn","return_ref":"unique","units":2+(i%2)},
              "v3", i%2) for i in range(12)]
    replies = s.simultaneous(plans)
    check([code for code,_ in replies], [200,409]*6)
    s.restart(1)
    check(command(s,"invoice",t,order="autumn",station=1)["returned"],2)
    check(command(s,"snapshot",t)["posting_count"],2)

def imported_dispatch_reversal(s):
    t = "vendor-returns"
    open_books(s, t, {"E":1,"S":3,"B":2,"W":3})
    status, first = s.send("sale", {"account":t,"order_no":"B-102","units_requested":5,
                                     "price_minor":"4","exchange_rate":"1", "lane":"bonded"}, "v2", 1)
    check(status,200)
    check(first["dispatch"],{"B":2,"E":1,"W":2})
    s.restart(1)
    give_back(s,t,"partial","B-102",3,station=1)
    check(command(s,"snapshot",t)["stock"],{"B":0,"E":1,"S":3,"W":3})
    check(command(s,"report",t,report="handoffs")["rows"],[{"doc":"B-102","warehouses":3}])

def closing_week_after_handover(s):
    tenant = "weekly-close"
    stock = {"E": 72, "W": 220, "N": 180}
    open_books(s, tenant, stock)
    rng = random.Random(34191)
    book, received, entitled = [], [], []
    for i in range(64):
        doc = f"WK-{i}"
        quantity, unit = rng.randrange(2, 6), rng.randrange(1, 84)
        rate = Decimal(rng.choice(["0.335", "0.5", "1.225", "1.125"]))
        bill = order(s, tenant, doc, quantity, str(unit), str(rate), station=i % 2)
        entitled.append(str(bankers(Decimal(quantity * unit) * rate)))
        received.append(bill["amount"])
        book.append((doc, quantity))
    rng.shuffle(book)
    for i, (doc, quantity) in enumerate(book):
        give_back(s, tenant, doc + "-partial", doc, quantity - 1, station=i % 2)
    s.restart(1)
    for i, (doc, _) in enumerate(reversed(book)):
        give_back(s, tenant, doc + "-final", doc, 1, station=i % 2)
    s.restart(0)
    close = command(s, "snapshot", tenant)
    check((received, close["net"], close["stock"], close["posting_count"]),
          (entitled, "0", stock, 3 * len(book)))


CASES = (posted_order_amounts, staged_credit, carrier_chain, replay_collision,
         carrier_document_numbers, shared_cutoff, parallel_counter, parallel_return_documents,
         closing_week_after_handover, imported_dispatch_reversal, empty_dock) + DOCK_CASES + CLEARANCE_CASES

CASES += tuple(FREIGHT_CASES)

CASES = tuple(ARCHIVE_CASES) + tuple(CASES)

# Retain the original inputs. Neighbouring variants of one public business rule share one score.
PAIRED_INPUTS = (
    ("freight_split_signed_remainder", "freight_split_priority"),
    ("freight_currency_half_even", "freight_per_component_sign"),
    ("freight_decimal_precision", "freight_component_names"),
    ("freight_outstanding_basis", "freight_retained_all_closed"),
    ("freight_charge_list", "freight_charge_schema"),
    ("freight_minor_format", "freight_rate_format"),
    ("freight_document_fields", "freight_basis_fields"),
    ("freight_withdraw_lifecycle", "freight_withdrawn_visible"),
    ("freight_stale_file", "freight_file_after_rejection"),
    ("freight_withdraw_stale", "freight_unknown_note"),
    ("freight_ledger_groups", "freight_zero_balance_rows"),
    ("freight_filing_semantic_replay", "freight_filing_fingerprint"),
    ("freight_business_identity", "freight_tenant_partition"),
    ("freight_separate_books", "freight_fresh_terminal"),
    ("freight_receipt_shape", "freight_unknown_order"),
    ("carrier_chain", "imported_dispatch_reversal"),
    ("replay_collision", "carrier_document_numbers"),
)
from reconciliation_cases import CASES as RECONCILIATION_CASES


def compact_checks(cases, pairs=PAIRED_INPUTS):
    by_name = {case.__name__: case for case in cases}
    secondary = {second for _, second in pairs}
    partners = dict(pairs)
    assert len(partners) == len(secondary) == len(pairs)
    assert not partners.keys() & secondary and (partners.keys() | secondary) <= by_name.keys()
    scored = []
    for name, primary in by_name.items():
        if name in secondary:
            continue
        if name not in partners:
            scored.append(primary)
            continue
        def related(service, original=primary, counterpart=by_name[partners[name]]):
            failures = []
            for case in (original, counterpart):
                try:
                    case(service)
                except AssertionError as error:
                    failures.append(f"{case.__name__}: {error}")
            assert not failures, " | ".join(failures)
        related.__name__ = name
        scored.append(related)
    return tuple(scored)


from month_end_cases import CASES as MONTH_END_CASES

# Published older settlement behavior is also exercised separately at release time.
prior_cases = compact_checks(CASES) + RECONCILIATION_CASES + MONTH_END_CASES
prior_by_name = {case.__name__: case for case in prior_cases}
assert len(prior_by_name) == len(prior_cases)
RELATED_SETTLEMENT_EXAMPLES = {'payout_currencies_and_orders_have_distinct_remainders': ('payout_rate_change_keeps_the_original_day_values',
                                                           'payout_wide_fx_and_old_receipt'),
 'returned_custody_restores_each_origin_after_batch_recovery': ('returned_custody_keeps_first_receipt_order_when_warehouses_merge',),
 'grid_minimizes_exact_cost_before_considering_earlier_rows': ('grid_requires_an_earlier_fee_to_yield_its_preferred_warehouse',
                                                               'grid_equal_cost_uses_codepoint_rows_and_dispatch_columns',
                                                               'grid_signed_raw_currency_keeps_neighboring_integers_before_row_rounding'),
 'temporal_annulling_a_nonhead_leaves_posted_cash_but_reopens_earlier_days': ('temporal_same_day_annulment_reveals_the_prior_published_instruction',),
 'temporal_filing_freezes_what_the_desk_knew_when_it_opened_the_packet': ('amendment_evidence_follows_the_packet_cut',),
 'offline_source_return_and_actual_warehouse_proofs_identify_different_faults': ()}

def score_rule(name, examples, by_name):
    if not examples:
        return by_name[name]
    def verify(service):
        failures = []
        for case in (name, *examples):
            try:
                by_name[case](service)
            except AssertionError as failure:
                failures.append(f"{case}: {failure}")
        if failures:
            raise AssertionError(" | ".join(failures))
    verify.__name__ = name
    return verify


from bank_quality_cases import CASES as BANK_CASES
from lot_quality_cases import CASES as LOT_CASES
from origin_quality_cases import CASES as ORIGIN_CASES

DESK_EXAMPLES = {'lot_split_picks_keep_original_rounding_positions': (),
 'lot_partial_return_follows_the_unreturned_issue_tail': (),
 'lot_readmitted_goods_join_the_live_fifo_tail': (),
 'lot_arrivals_cover_the_oldest_open_issue_positions': ('lot_missing_stock_uses_the_issue_estimate_until_matched',),
 'lot_purchase_reprice_reaches_every_resale_generation': ('lot_returned_provisional_units_still_await_supplier_cost',),
 'lot_voiding_an_old_advice_removes_it_from_future_fallbacks': (),
 'lot_each_cost_delta_respects_its_own_original_period': (),
 'lot_old_editions_retain_only_then_known_cost_applications': (),
 'lot_return_application_checks_the_rma_warehouse_and_issue_room': (),
 'lot_concurrent_claims_share_the_real_dispatch_allowance': (),
 'bank_packet_trade_cut': ('bank_original_currency_payment',),
 'bank_maximum_complete_rows': ('bank_maximum_money_after_count', 'bank_exact_whole_vouchers'),
 'bank_all_optimum_support': ('bank_optional_unmatched_line',),
 'bank_manual_partial_claim': ('bank_indirect_changed_rows',),
 'bank_release_selected_claims': ('bank_atomic_claim_rejection',),
 'bank_frozen_review_generations': ('bank_reprint_business_decision',),
 'bank_close_books_suspense': (),
 'bank_refresh_competing_book': (),
 'bank_parallel_statement_closing': (),
 'bank_parallel_review_decisions': (),
 'origin_joint_boxes_cannot_both_claim_the_same_pieces': ('origin_whole_piece_bounds_control_certificate_thresholds',
                                                          'origin_small_imports_match_every_possible_integer_allocation',
                                                          'origin_bulk_repacking_scales_by_pieces_without_rounding'),
 'origin_repacked_lots_keep_shared_ancestry_and_leftovers': ('origin_later_tally_changes_the_bound_of_an_untouched_sibling',),
 'origin_bounded_draw_and_recorded_waste_constrain_the_manifest': ('origin_contradictory_mark_tallies_have_no_legal_allocation',),
 'origin_stock_and_origin_must_exist_before_withdrawal': ('origin_equal_work_numbers_keep_the_first_slip_order',),
 'origin_corrections_replace_before_applying_the_work_cutoff': (),
 'origin_amended_slip_replays_its_first_acknowledgement': ('origin_two_desks_correct_one_predecessor_once',),
 'origin_appendix_uses_the_seal_clock_between_draft_and_print': ('origin_old_certificate_survives_new_paper_and_counter_restart',
                                                                 'origin_empty_cutoff_cannot_import_another_trace_or_tenant'),
 'origin_only_proven_goods_can_occupy_a_certificate_number': ()}

all_desks = tuple(LOT_CASES) + tuple(BANK_CASES) + tuple(ORIGIN_CASES)
desks = {case.__name__: case for case in all_desks}
assert len(desks) == len(all_desks)
covered = {name for score, examples in RELATED_SETTLEMENT_EXAMPLES.items() for name in (score, *examples)}
covered_desks = {name for score, examples in DESK_EXAMPLES.items() for name in (score, *examples)}
assert covered <= prior_by_name.keys() and covered_desks <= desks.keys()
COMPAT_CASES = (tuple(case for case in prior_cases if case.__name__ not in covered)
                + tuple(case for case in all_desks if case.__name__ not in covered_desks))
CASES = (tuple(score_rule(name, examples, prior_by_name) for name, examples in RELATED_SETTLEMENT_EXAMPLES.items())
         + tuple(score_rule(name, examples, desks) for name, examples in DESK_EXAMPLES.items()))
assert len(CASES) == len({case.__name__ for case in CASES})


# Earlier settlements remain individually available for compatibility investigations.
COMPAT_CASES += CASES
from claim_evidence_cases import CASES as CLAIM_EVIDENCE_CASES
from claim_workflow_cases import CASES as CLAIM_WORKFLOW_CASES
from claim_counter_cases import CASES as CLAIM_COUNTER_CASES

from joint_quote_cases import CASES as JOINT_QUOTE_CASES
from joint_fund_cases import CASES as JOINT_FUND_CASES
from joint_archive_cases import CASES as JOINT_ARCHIVE_CASES
from joint_customs_cases import CASES as JOINT_CUSTOMS_CASES

old_claims = {case.__name__: case for case in CLAIM_EVIDENCE_CASES + CLAIM_WORKFLOW_CASES + CLAIM_COUNTER_CASES}
BASE_CLAIMS = (
    "claim_end_to_end_handover_keeps_the_trading_ledger_intact",
    "claim_restart_between_payment_and_signature_reuses_first_receipt",
    "claim_import_distinguishes_line_order_from_cover_priority",
)
COMPAT_CASES += tuple(case for name, case in old_claims.items() if name not in BASE_CLAIMS)
CASES = (tuple(old_claims[name] for name in BASE_CLAIMS) + JOINT_QUOTE_CASES + JOINT_FUND_CASES
         + JOINT_ARCHIVE_CASES + JOINT_CUSTOMS_CASES)
assert len(CASES) == len({case.__name__ for case in CASES})
assert not {case.__name__ for case in CASES} & {case.__name__ for case in COMPAT_CASES}


if __name__ == "__main__":
    args = sys.argv[1:]
    if args in (["--list-checks"], ["--list-compat"]):
        cases = CASES if args[0] == "--list-checks" else COMPAT_CASES
        print(json.dumps([c.__name__ for c in cases]))
        raise SystemExit(0)
    if args:
        if args[0] == "--compat":
            CASES = COMPAT_CASES
        elif args[0] != "--check":
            raise SystemExit("可用参数为 --list-checks、--check 名称、--list-compat、--compat [名称]")
        if len(args) == 2 and args[1] in {case.__name__ for case in CASES}:
            CASES = tuple(case for case in CASES if case.__name__ == args[1])
        elif args != ["--compat"]:
            raise SystemExit("请给出对应清单列出的名称")
    passed = failed = errors = 0
    print("SHISHAN_CASE_TRACKING", flush=True)
    with Cluster() as service:
        for case in CASES:
            print(f"START {case.__name__}", flush=True)
            try:
                case(service)
            except AssertionError as error:
                failed += 1
                print(f"FAIL {case.__name__}: {error}")
            except Exception as error:
                errors += 1
                print(f"ERROR {case.__name__}: {type(error).__name__}", flush=True)
                traceback.print_exc()
            else:
                passed += 1
                print(f"PASS {case.__name__}")
    print(f"SHISHAN_TEST_RESULT: passed={passed} failed={failed+errors} total={len(CASES)}")
    raise SystemExit(2 if errors else int(failed>0))
