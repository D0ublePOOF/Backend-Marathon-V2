from contextlib import ExitStack
from random import Random
from client import Client, accepted, burst, run, same

def open_pair(c, funds=300):
    accepted(c.call("open", account="出票方", opening=str(funds)))
    accepted(c.call("open", account="收款方", opening="0"))

def post(c, ref="receipt", amount=10, fee=1):
    return c.call("post", ref=ref, **{"from":"出票方", "to":"收款方", "amount":str(amount), "fee":str(fee)})

def balance(c, who):
    return int(accepted(c.call("balance", account=who))["balance"])

def statement(c, ref):
    rows = accepted(c.call("statement", ref=ref))["legs"]
    return {r["account"]: int(r["delta"]) for r in rows}

def retained_minor_units(db):
    rng = Random(930001)
    expected = {}
    with Client(db) as writer:
        for sequence in range(10):
            account = f"opening-{sequence}"
            value = (1 << 53) + 2 * rng.randrange(1, 100_000) + 1
            accepted(writer.call("open", account=account, opening=str(value)))
            expected[account] = value
    with Client(db) as audit:
        same({account: balance(audit, account) for account in expected}, expected)


def mixed_counter_and_legacy_register(db):
    cents = [29, 58, 57, 113, 402, 8, 37, 123]
    got = []
    with Client(db) as cashier, Client(db) as reader:
        open_pair(cashier, 100000)
        for i, value in enumerate(cents):
            receipt = f"v1/{i}"
            accepted(cashier.call("legacyPay", bill=receipt, payer="出票方", payee="收款方",
                                  yuan=f"{value // 100}.{value % 100:02}", charge="0.02"))
            got.append(statement(reader, receipt)["收款方"])
            duplicate = post(reader, receipt, value, 2)
            got.append(duplicate.get("ok"))
    same(got, [x for v in cents for x in (v, True)])

def expense_claim_reopened_after_shift(db):
    with Client(db) as first:
        open_pair(first)
        accepted(post(first, fee=7))
    with Client(db) as backup:
        accepted(post(backup, fee=7))
        same(post(backup, fee=8), {"ok":False,"code":"CONFLICT"})
        same(statement(backup, "receipt"), {"出票方":-17, "收款方":10, "@fees":7})

def counter_reads_committed_cash(db):
    with Client(db) as cashier, Client(db) as inquiry:
        open_pair(cashier, 90)
        same(balance(inquiry, "出票方"), 90)
        accepted(post(cashier, amount=20, fee=1))
        same(balance(inquiry, "出票方"), 69)
        same(balance(inquiry, "收款方"), 20)

def opposing_shifts_share_available_funds(db):
    with ExitStack() as stack:
        counters = [stack.enter_context(Client(db)) for _ in range(6)]
        open_pair(counters[0], 54)
        for c in counters:
            accepted(c.call("health"))
        # Reuse the same batch of cashiers in reverse dispatch order on the second round.
        committed = []
        for round_no in range(2):
            calls = [lambda i=i, c=c: post(c, f"P/{round_no}/{i}", 8, 3)
                     for i, c in enumerate(counters[::1 if round_no == 0 else -1])]
            committed.extend(burst(calls))
        same(sum(x["ok"] for x in committed), 4)
        same({x.get("code") for x in committed if not x["ok"]}, {"FUNDS"})
        same(balance(counters[0], "出票方"), 10)
        same(balance(counters[-1], "@fees"), 12)

def cancel_and_reconcile_statement(db):
    with Client(db) as first:
        open_pair(first, 500)
        accepted(post(first, amount=45, fee=6))
        accepted(first.call("reverse", ref="receipt", undo="CN.1"))
    with Client(db) as audit:
        accepted(audit.call("reverse", ref="receipt", undo="CN.1"))
        same(audit.call("reverse", ref="receipt", undo="CN.2"), {"ok":False,"code":"REVERSED"})
        same(statement(audit, "CN.1"), {acct:-n for acct,n in statement(audit, "receipt").items()})
        same(accepted(audit.call("report", name="settlement_exceptions"))["rows"], [])
        same(balance(audit, "@fees"), 0)

def retry_after_reconciliation_hold(db):
    with Client(db) as c:
        open_pair(c, 200)
        accepted(c.call("open", account="分店", opening="10"))
        accepted(post(c, amount=72, fee=3))
        accepted(c.call("post", ref="branch", **{"from":"收款方","to":"分店","amount":"72","fee":"0"}))
        same(c.call("reverse", ref="receipt", undo="hold"), {"ok":False,"code":"FUNDS"})
        same(c.call("statement", ref="hold"), {"ok":False,"code":"MISSING"})
        accepted(c.call("reverse", ref="branch", undo="cash-return"))
        accepted(c.call("reverse", ref="receipt", undo="hold"))
        same([balance(c, who) for who in ("出票方","收款方","分店","@fees")], [200,0,10,0])

def interleaved_restarts_and_books(db):
    rng = Random(341107)
    model = {}
    for path in [db, db.with_name("other.sqlite")]:
        with Client(path) as c:
            open_pair(c, 1000)
            accepted(c.call("open", account="local", opening="0"))
        model[path] = 0
    for i in range(8):
        path = db if i % 3 else db.with_name("other.sqlite")
        with Client(path) as writer, Client(path) as reader:
            same(balance(reader, "收款方"), model[path])
            n = rng.randrange(1, 37)
            accepted(post(writer, f"shift-{i}", n, 1))
            model[path] += n
            same(balance(reader, "收款方"), model[path])

def randomized_conservation_across_reopens(db):
    rng = Random(771903)
    expected = 10_000
    credited = 0
    with Client(db) as c:
        accepted(c.call("open", account="payer", opening=str(expected)))
        accepted(c.call("open", account="payee", opening="0"))
        same(c.call("post", ref="fee-floor", **{"from":"payer", "to":"payee", "amount":"10000", "fee":"1"}),
             {"ok":False, "code":"FUNDS"})
    for group in range(2):
        with Client(db) as writer, Client(db) as reader:
            for index in range(group * 4, group * 4 + 4):
                amount = rng.randint(1, 100)
                fee = rng.randint(0, 9)
                accepted(writer.call("post", ref=f"generated/{index}", **{"from":"payer", "to":"payee",
                    "amount":str(amount), "fee":str(fee)}))
                expected -= amount + fee
                credited += amount
                same(balance(reader, "payer"), expected)
                same(balance(reader, "payee"), credited)

def statement_and_report_reconcile_after_reversal(db):
    with Client(db) as c:
        open_pair(c, 900)
        accepted(post(c, "audit", 83, 7))
        accepted(c.call("reverse", ref="audit", undo="audit/reversal"))
    with Client(db) as audit:
        original = statement(audit, "audit")
        reversal = statement(audit, "audit/reversal")
        same({name: original[name] + reversal[name] for name in original},
             {"出票方":0, "收款方":0, "@fees":0})
        rows = accepted(audit.call("report", name="settlement_exceptions"))["rows"]
        same(rows, [])

def published_closure_preserves_big_integer_book(db):
    original = 999999999999999999
    with Client(db) as cashier, Client(db) as clerk:
        open_pair(cashier, original)
        for index in range(10):
            accepted(cashier.call("open", account=f"cash-{index}", opening=str(original)))
        accepted(post(cashier, "cash-sale", 213, 17))
        preview = accepted(clerk.call("closingPreview", batch="night-010"))
        same({k: preview[k] for k in ("revision", "total", "fees", "posted", "reversed", "state")},
             {"revision":"13", "total":str(11 * original), "fees":"17", "posted":1,
              "reversed":0, "state":"pending"})
        rows = {line["account"]: line for line in preview["accounts"]}
        same(rows["@fees"], {"account":"@fees", "opening":"0", "movement":"17", "balance":"17"})
        same(rows["出票方"]["balance"], str(original - 230))
    with Client(db) as old_terminal:
        settled = accepted(old_terminal.call("legacyClose", sheet="night-010", serial="00013"))
        same(settled, {**preview, "state":"published"})
        same(accepted(old_terminal.call("closingRead", batch="night-010")), settled)
        same(balance(old_terminal, "出票方"), original - 230)


def superseded_closure_never_unposts_a_later_sale(db):
    with Client(db) as cashier, Client(db) as repair:
        open_pair(cashier, 450)
        start = accepted(repair.call("closingPreview", batch="old-shift"))
        accepted(post(cashier, "late-sale", 123, 19))
        finish = accepted(repair.call("closingCommit", batch="old-shift", revision=start["revision"]))
        same(finish["state"], "superseded")
        same(finish["accounts"], start["accounts"])
        same(balance(cashier, "出票方"), 308)
        same(statement(repair, "late-sale"), {"出票方":-142, "收款方":123, "@fees":19})
        next_preview = accepted(repair.call("closingPreview", batch="new-shift"))
        same(int(next_preview["revision"]), int(start["revision"]) + 1)
        same(next_preview["total"], "450")


def new_account_and_only_successful_changes_advance_watermark(db):
    with Client(db) as cashier, Client(db) as auditor:
        open_pair(cashier, 99)
        prior = accepted(auditor.call("closingPreview", batch="pending"))
        same(post(cashier, "above-funds", 99, 1), {"ok":False, "code":"FUNDS"})
        same(accepted(auditor.call("closingPreview", batch="after-rejected"))["revision"], prior["revision"])
        accepted(cashier.call("open", account="third", opening="25"))
        same(accepted(auditor.call("closingCommit", batch="pending", revision=prior["revision"]))["state"], "superseded")
        new = accepted(auditor.call("closingPreview", batch="after-opening"))
        same((new["revision"], new["total"]), (str(int(prior["revision"]) + 1), "124"))
        same(accepted(cashier.call("closingPreview", batch="pending"))["accounts"], prior["accounts"])


def concurrent_closing_and_legacy_replays_keep_original_receipt(db):
    with Client(db) as a, Client(db) as b:
        open_pair(a, 150)
        accepted(post(a, "coupon", 21, 6))
        accepted(a.call("reverse", ref="coupon", undo="cancel"))
        batch = accepted(a.call("closingPreview", batch="mixed"))
        revision = batch["revision"]
        same(b.call("legacyClose", sheet="mixed", serial="-1"), {"ok":False, "code":"INVALID"})
        same(a.call("closingCommit", batch="mixed", revision="9223372036854775807"), {"ok":False, "code":"CONFLICT"})
        result = burst([lambda: a.call("closingCommit", batch="mixed", revision=revision),
                        lambda: b.call("legacyClose", sheet="mixed", serial="00" + revision)])
        same(result, [{**batch, "state":"published"}] * 2)
        same((batch["fees"], batch["posted"], batch["reversed"]), ("0", 1, 1))
        accepted(post(a, "after", 19, 17))
    with Client(db) as resumed:
        same(resumed.call("closingCommit", batch="mixed", revision=revision), result[0])
        same(balance(resumed, "出票方"), 114)

def prepare_bank(c, label, upload, rows):
    return c.call("bankStage", batch=label, upload=upload, rows=[{"account": a, "balance": str(n)} for a, n in rows])


def bank_tape_detects_explicit_missing_and_unexpected_rows(db):
    with Client(db) as c, Client(db) as counterpart:
        open_pair(c, 900)
        accepted(post(c, "for-bank", 71, 3))
        snap = accepted(c.call("closingPreview", batch="B_01"))
        tape = accepted(prepare_bank(c, "B_01", "001", [("@fees", 4), ("出票方", 826), ("单外", 15)]))
        same(tape["state"], "pending")
        same(c.call("bankPublish", batch="B_01", upload="001", revision=snap["revision"]), {"ok":False, "code":"PENDING"})
        accepted(counterpart.call("closingCommit", batch="B_01", revision=snap["revision"]))
        settled = accepted(counterpart.call("bankPublish", batch="B_01", upload="001", revision="0" + snap["revision"]))
        same(settled["differences"], [
            {"account":"@fees", "expected":"3", "actual":"4", "kind":"amount", "difference":"1"},
            {"account":"单外", "expected":None, "actual":"15", "kind":"unexpected", "difference":"15"},
            {"account":"收款方", "expected":"71", "actual":None, "kind":"missing", "difference":"-71"},
        ])


def bank_tape_replays_legacy_amounts_and_serializes_concurrent_finalization(db):
    amount = 945000000000000033
    with Client(db) as a, Client(db) as b:
        open_pair(a, amount)
        snap = accepted(a.call("closingPreview", batch="team-2"))
        rows = [("出票方", amount), ("收款方", 0), ("@fees", 0)]
        tape = accepted(prepare_bank(a, "team-2", "A", rows))
        old = b.call("legacyBankStage", sheet="team-2", tape="A", slips=[
            {"wallet": key, "yuan": f"{value // 100}.{value % 100:02d}"} for key, value in reversed(rows)])
        same(old, tape)
        same(prepare_bank(a, "team-2", "A", [("@fees", 1)]), {"ok":False, "code":"CONFLICT"})
        same(prepare_bank(a, "team-2", "B", [("@fees", 1), ("@fees", 2)]), {"ok":False, "code":"INVALID"})
        accepted(a.call("closingCommit", batch="team-2", revision=snap["revision"]))
        same(b.call("bankPublish", batch="team-2", upload="A", revision="9223372036854775807"), {"ok":False, "code":"CONFLICT"})
        outcomes = burst([lambda: c.call("bankPublish", batch="team-2", upload="A", revision=snap["revision"]) for c in (a, b)])
        same(outcomes, [{**tape, "state":"matched"}] * 2)


def late_bank_publication_cannot_rewrite_an_open_day(db):
    with Client(db) as a, Client(db) as b:
        open_pair(a, 1000)
        snap = accepted(a.call("closingPreview", batch="old-close"))
        accepted(prepare_bank(a, "old-close", "bank-old", [("出票方", 1000), ("收款方", 0), ("@fees", 0)]))
        accepted(a.call("closingCommit", batch="old-close", revision=snap["revision"]))
        accepted(post(b, "next-shift", 300, 7))
        close = accepted(a.call("bankPublish", batch="old-close", upload="bank-old", revision=snap["revision"]))
        same(close["state"], "superseded")
        same(close["differences"], [])
        same([balance(a, account) for account in ("出票方", "收款方", "@fees")], [693, 300, 7])
        same(statement(b, "next-shift"), {"出票方":-307, "收款方":300, "@fees":7})


def frozen_voucher_register_excludes_later_activity_and_binds_page_token(db):
    with Client(db) as a, Client(db) as b:
        open_pair(a, 500)
        accepted(post(a, "issue/甲", 31, 4))
        accepted(post(a, "issue/乙", 90, 7))
        accepted(a.call("reverse", ref="issue/乙", undo="cancel/乙"))
        snap = accepted(b.call("closingPreview", batch="handoff"))
        same(b.call("closingLedger", batch="handoff"), {"ok":False, "code":"PENDING"})
        accepted(b.call("closingCommit", batch="handoff", revision=snap["revision"]))
        first = accepted(b.call("closingLedger", batch="handoff", limit=2))
        same(first["total"], 3)
        same([(row["ref"], row["revision"]) for row in first["entries"]], [("issue/甲", "3"), ("issue/乙", "4")])
        accepted(post(a, "future", 61, 6))
        second = accepted(a.call("legacyClosingLedger", sheet="handoff", max=2, cursor=first["next"]))
        same([(row["ref"], row["revision"]) for row in second["entries"]], [("cancel/乙", "5")])
        same(second["next"], None)
        same(b.call("closingVoucher", batch="handoff", ref="future"), {"ok":False, "code":"MISSING"})
        second_snap = accepted(a.call("closingPreview", batch="fresh"))
        accepted(a.call("closingCommit", batch="fresh", revision=second_snap["revision"]))
        same(a.call("closingLedger", batch="fresh", after=first["next"]), {"ok":False, "code":"CONFLICT"})

def published_bank(c, batch="shift", upload="bank", reported=22):
    open_pair(c, 100)
    snap = accepted(c.call("closingPreview", batch=batch))
    accepted(prepare_bank(c,batch,upload,[("出票方",100), ("收款方",reported), ("@fees",0)]))
    accepted(c.call("closingCommit", batch=batch,revision=snap["revision"]))
    accepted(c.call("bankPublish",batch=batch,upload=upload,revision=snap["revision"]))
    return snap["revision"]


def bank_review_rejection_can_be_corrected(db):
    """漏交差异户处置时返回 COVERAGE，同一编号仍可补交。成功后从另一柜台读回首次处置，真实收款余额不变。"""
    with Client(db) as a, Client(db) as b:
        revision = published_bank(a)
        ticket = dict(batch="shift", upload="bank", review="review/甲", revision=revision, comment="照会")
        same(b.call("bankReview", **ticket, dispositions=[{"account":"额外账户","result":"ack"}]), {"ok":False,"code":"COVERAGE"})
        result = accepted(a.call("bankReview", **ticket, dispositions=[{"account":"收款方","result":"carry"}]))
        same(result["carried"],1)
        same(b.call("bankReviewRead",batch="shift",upload="bank"),result)
        same(balance(b,"收款方"),0)


def bank_review_legacy_replay_keeps_first_comment(db):
    """银行差异已签，老柜机用补零修订和 WATCH 重放可取同一结论。改备注返回 CONFLICT，重启后仍能读取首办的备注。"""
    with Client(db) as a:
        revision = published_bank(a)
        args = dict(batch="shift", upload="bank", review="原票", revision=revision, comment="首份 🧾",
                    dispositions=[{"account":"收款方","result":"carry"}])
        first = accepted(a.call("bankReview",**args))
    with Client(db) as b:
        old = dict(sheet="shift",tape="bank",ticket="原票",serial="00"+revision,notes="首份 🧾",
                   items=[{"wallet":"收款方","seal":"WATCH"}])
        same(b.call("legacyReviewBank",**old),first)
        same(b.call("legacyReviewBank",**{**old,"notes":"改签"}),{"ok":False,"code":"CONFLICT"})
        same(b.call("bankReviewRead",batch="shift",upload="bank")["comment"],"首份 🧾")


def voucher_reprint_preserves_reversal_legs(db):
    """两柜台先付款再冲销，日切重启后查旧冲销号，仍是原票对应的三方反向分录。冲销手续费与本金都能逐户对平。"""
    with Client(db) as a:
        open_pair(a,240)
        accepted(post(a,"原件",31,4))
        accepted(a.call("reverse",ref="原件",undo="冲正"))
        snap = accepted(a.call("closingPreview",batch="print"))
        accepted(a.call("closingCommit",batch="print",revision=snap["revision"]))
    with Client(db) as reader:
        entry = accepted(reader.call("closingVoucher", batch="print",ref="冲正"))["entry"]
        same((entry["ref"],entry["kind"],entry["revision"]),("冲正","R","4"))
        same({row["account"]:int(row["delta"]) for row in entry["legs"]},
             {"出票方":35,"收款方":-31,"@fees":-4})


def certificate_hash_uses_canonical_frozen_bytes(db):
    """含非 ASCII 凭证号的日切发布后，证书按整份 document 的 ASCII 紧凑排序 JSON 算 SHA-256。凭证与日切余额均包含在同一签章中。"""
    import hashlib, json
    with Client(db) as c:
        open_pair(c,500)
        accepted(post(c,"收银 🧾",31,4))
        snap=accepted(c.call("closingPreview",batch="证书"))
        accepted(c.call("closingCommit",batch="证书",revision=snap["revision"]))
        certificate=accepted(c.call("closingCertificate",batch="证书"))
        doc=certificate["document"]
        same([entry["ref"] for entry in doc["entries"]],["收银 🧾"])
        same((doc["accounts"],doc["fees"]),(snap["accounts"],"4"))
        wire=json.dumps(doc, ensure_ascii=True, sort_keys=True, separators=(",",":")).encode("ascii")
        same(certificate["seal"],hashlib.sha256(wire).hexdigest())


def certificate_verification_pins_revision_after_restart(db):
    """日切签章后又过账并重启，按原修订验证仍为真。改印章为 false，改修订返回 CONFLICT，不能按新营业账重算旧章。"""
    with Client(db) as a:
        open_pair(a,500)
        snap=accepted(a.call("closingPreview",batch="old"))
        revision=snap["revision"]
        accepted(a.call("closingCommit",batch="old",revision=revision))
        cert=accepted(a.call("closingCertificate",batch="old"))
        accepted(post(a,"later",25,4))
    with Client(db) as b:
        args=dict(batch="old",revision=revision,seal=cert["seal"])
        same(b.call("verifyCertificate",**args),{"ok":True,"valid":True})
        same(b.call("verifyCertificate",**{**args,"seal":"0"*64}),{"ok":True,"valid":False})
        same(b.call("verifyCertificate",**{**args,"revision":"99"}),{"ok":False,"code":"CONFLICT"})


def concurrent_bank_reviews_cannot_replace_the_winner(db):
    """两柜台用不同工单、不同处置同时复核同一差异。仅首次成功，第二份返回 CONFLICT，班后回查只能看到最终获准的原意见。"""
    with Client(db) as a, Client(db) as b:
        revision=published_bank(a)
        opts=[(a,"A","carry"),(b,"B","ack")]
        results=burst([lambda c=c,name=name,choice=choice: c.call("bankReview",
            batch="shift",upload="bank",review=name,revision=revision,comment=name,
            dispositions=[{"account":"收款方","result":choice}]) for c,name,choice in opts])
        same(sum(r["ok"] for r in results),1)
        same(next(r for r in results if not r["ok"]),{"ok":False,"code":"CONFLICT"})
        same(b.call("bankReviewRead",batch="shift",upload="bank"),next(r for r in results if r["ok"]))


def matched_bank_cannot_acquire_an_exception_review(db):
    """银行单与冻结余额完全相符时，事后尝试用差异复核写入处置，返回 NO_EXCEPTIONS。重读银行单仍是 matched 且无差异。"""
    with Client(db) as a:
        revision=published_bank(a,reported=0)
        reply=a.call("bankReview",batch="shift",upload="bank",review="空单",revision=revision,
                     comment="",dispositions=[{"account":"收款方","result":"ack"}])
        same(reply,{"ok":False,"code":"NO_EXCEPTIONS"})
        bank=accepted(a.call("bankRead",batch="shift",upload="bank"))
        same((bank["state"],bank["differences"]),("matched",[]))


from account_cases import CASES as additional_cases

COMPAT_CASES = [
    retained_minor_units,
    mixed_counter_and_legacy_register,
    expense_claim_reopened_after_shift,
    counter_reads_committed_cash,
    opposing_shifts_share_available_funds,
    cancel_and_reconcile_statement,
    retry_after_reconciliation_hold,
    interleaved_restarts_and_books,
    randomized_conservation_across_reopens,
    statement_and_report_reconcile_after_reversal,
    published_closure_preserves_big_integer_book,
    superseded_closure_never_unposts_a_later_sale,
    new_account_and_only_successful_changes_advance_watermark,
    concurrent_closing_and_legacy_replays_keep_original_receipt,
    bank_tape_detects_explicit_missing_and_unexpected_rows,
    bank_tape_replays_legacy_amounts_and_serializes_concurrent_finalization,
    late_bank_publication_cannot_rewrite_an_open_day,
    frozen_voucher_register_excludes_later_activity_and_binds_page_token,
    bank_review_rejection_can_be_corrected,
    bank_review_legacy_replay_keeps_first_comment,
    voucher_reprint_preserves_reversal_legs,
    certificate_hash_uses_canonical_frozen_bytes,
    certificate_verification_pins_revision_after_restart,
    concurrent_bank_reviews_cannot_replace_the_winner,
    matched_bank_cannot_acquire_an_exception_review,
] + additional_cases


from remit_cases import CASES as remit_cases
from cash_tape_cases import remit_counter_tape_control, remit_counter_rejected_strip_reuses_cassette
BASE = [expense_claim_reopened_after_shift, opposing_shifts_share_available_funds,
        cancel_and_reconcile_statement, concurrent_closing_and_legacy_replays_keep_original_receipt,
        bank_tape_detects_explicit_missing_and_unexpected_rows, certificate_hash_uses_canonical_frozen_bytes,
        bank_review_rejection_can_be_corrected]
from account_cases import test_turnover_gross_sides
CASES = BASE + [test_turnover_gross_sides] + remit_cases + [remit_counter_tape_control]


if __name__ == "__main__":
    import json, sys
    if sys.argv[1:] == ["--list-checks"]:
        print(json.dumps([case.__name__ for case in CASES]))
    else:
        contention = (
            opposing_shifts_share_available_funds,
            concurrent_closing_and_legacy_replays_keep_original_receipt,
            concurrent_bank_reviews_cannot_replace_the_winner,
            bank_tape_replays_legacy_amounts_and_serializes_concurrent_finalization,
        )
        if sys.argv[1:] == ["--compat"]:
            raise SystemExit(run(COMPAT_CASES + [remit_counter_rejected_strip_reuses_cassette], additional_cases, contention))
        raise SystemExit(run(CASES, [test_turnover_gross_sides],
                             [case for case in contention if case in CASES]))
