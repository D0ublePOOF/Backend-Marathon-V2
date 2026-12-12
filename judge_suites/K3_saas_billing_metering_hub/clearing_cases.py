"""Two stamped bank books and their public paper tickets."""

import sys

from race import burst
from transport import service
from trust_cases import Desk, alloc, charge, history, remit, row, terms

EARLY = "2026-03-01"
MIDDLE = "2026-03-12"
LATE = "2026-03-23"


def check(actual, expected, operation):
    assert actual == expected


def station(request, shared_counters):
    first, second, file = shared_counters
    site = Desk(request.node.name, first, second, file)
    check(site.sale("enroll", plan="Field")[0], 201, "enroll")
    return site


def lane(left="A", right="X", cap="*"):
    return {"from": left, "to": right, "cap": str(cap)}


def ticket(amount=6, routes=None, **extra):
    return {"transfer": "T", "fromBook": "L", "toBook": "R", "debit": "debit",
            "credit": "credit", "parent": "original", "day": MIDDLE, "amount": str(amount),
            "routes": [lane()] if routes is None else routes, **extra}


def clearing(site, name, packet, station=0, version="v3"):
    desk = site.second if station else site.first
    return desk("POST", f"/clearing/{version}/{name}", {"tenant": site.tenant, **packet})


def ordinary(site, book, event):
    return site.send(event["kind"], {"book": book, **{k: v for k,v in event.items() if k != "kind"}})


def signed_paper(site, dest=None, source_amount=20):
    history(site, [row("a", source_amount, "A")],
            [(remit("original", source_amount, EARLY), [("a", source_amount)])], book="L")
    history(site, dest if dest is not None else [row("x", 20, "X")], book="R")


def receipt(book, name, serial, amounts, day=MIDDLE):
    return dict(book=book, ticket=name, serial=serial, day=day, allocation=alloc(amounts))


def test_clearing_two_real_signed_books_can_reassign_a_shared_destination(request, shared_counters):
    """两本从营业台开票签出的簿，左边有两种实退来源，右边的同一组要让给去向较少的来源。两联逐票扣收并同时记账。"""
    s = station(request, shared_counters)
    for month, key in enumerate(("a", "b", "x", "y"), 1):
        charge(s, key, f"2025-{month:02d}", 2)
    for book, items in [("L", [row("a", 0, "A"), row("b", 0, "B")]),
                        ("R", [row("x", 0, "X"), row("y", 0, "Y")])]:
        check(s.send("open", {"book": book, "lines": terms(items)})[0], 201, "open")
    check(ordinary(s, "L", remit("original", 12, EARLY, ["A","B"]))[0], 201, "post")
    form = ticket(12, [lane("A", "X"), lane("A", "Y"), lane("B", "X", 6)])
    expected = dict(transfer="T", debit=receipt("L", "debit", 2, [("a", -6), ("b", -6)]),
                    credit=receipt("R", "credit", 1, [("x", 6), ("y", 6)]))
    check(clearing(s, "move", form), (201, expected), "move")
    check([s.send("view", {"book": b, "day": LATE})[1]["paid"] for b in ("L","R")], ["0","12"], "view")


def test_clearing_parent_and_signed_routes_can_be_short_even_when_both_books_have_cash(request, shared_counters):
    """左簿另一笔收款不能替指定原款退钱。右簿能收到总额但去向签限差一分时也需退票；改好原号便能再次办理。"""
    s = station(request, shared_counters)
    history(s, [row("a", 20, "A"), row("b", 20, "B")],
            [(remit("original", 8, EARLY), [("a", 8)]),
             (remit("other", 8, EARLY, ["B"]), [("b", 8)])], book="L")
    history(s, [row("x", 20, "X"), row("y", 20, "Y")], book="R")
    weak = [lane("A", "X", 4), lane("A", "Y", 3), lane("B", "Y")]
    check(clearing(s, "move", ticket(9, weak)), (409, {"error": "clearing_source"}), "move")
    check(clearing(s, "move", ticket(8, weak)), (409, {"error": "clearing_route"}), "move")
    check(clearing(s, "copy", {"transfer": "T"}), (404, {"error": "clearing_ticket"}), "copy")
    status, accepted = clearing(s, "move", ticket(8, [lane("A", "X", 4), lane("A", "Y", 4)]))
    check(status, 201, "move")
    check((accepted["debit"]["serial"], accepted["credit"]["serial"]), (3, 1), "move")


def test_clearing_backdated_local_history_refuses_both_legs_without_using_numbers(request, shared_counters):
    """右簿单独可收本笔，插回早日后却会挤掉已签晚款。左簿和改挂号必须一并退回，减额复办的序号连续。"""
    s = station(request, shared_counters)
    history(s, [row("a", 10, "A")], [(remit("original", 10, EARLY), [("a", 10)])], book="L")
    history(s, [row("x", 10, "X")], [(remit("reserved", 8, LATE, ["X"]), [("x", 8)])], book="R")
    check(clearing(s, "move", ticket(5)), (409, {"error": "clearing_history"}), "move")
    check(s.send("copy", {"book": "L", "ticket": "debit"}), (404, {"error": "trust_ticket"}), "copy")
    check([s.send("view", {"book": b, "day": LATE})[1]["cut"] for b in ["L","R"]], [1,1], "view")
    check(clearing(s, "move", ticket(2)), (201, dict(transfer="T",
          debit=receipt("L","debit",2,[("a",-2)]), credit=receipt("R","credit",2,[("x",2)]))), "move")


def test_clearing_an_earlier_entry_cannot_break_a_later_partners_signed_limits(request, shared_counters):
    """补录的普通来款或第三簿改挂都会改变后笔右联的组份额。各簿自身仍有余额时，也要保住先前签过的组间上限。"""
    s = station(request, shared_counters)
    signed_paper(s, [row("x", 5, "X"), row("y", 20, "Y")])
    history(s, [row("c", 12, "C")], [(remit("other", 12, EARLY, ["C"]), [("c", 12)])], book="C")
    first = ticket(6, [lane("A", "X", 3), lane("A", "Y", 3)], day=LATE)
    check(clearing(s, "move", first)[0], 201, "move")
    second = ticket(5, [lane("C","X")], fromBook="C", parent="other", transfer="T2", debit="give", credit="take")
    check(clearing(s, "move", second), (409, {"error": "clearing_history"}), "move")
    check(ordinary(s, "R", remit("late", 5, MIDDLE, ["X"])), (409, {"error": "clearing_history"}), "post")
    check(s.send("view", {"book":"C", "day":LATE})[1]["cut"], 1, "view")
    check(ordinary(s, "R", remit("late", 2, MIDDLE, ["X"]))[0], 201, "post")


def test_clearing_frozen_paper_copy_and_each_books_historical_cut_survive_restart(request, shared_counters):
    """迟到款在签限内重排目标票。冷启动重印两联仍取首签，往日核账则分别按两本簿的业务日与收件号重算。"""
    s = station(request, shared_counters)
    signed_paper(s, [row("x", 5, "X"), row("y", 20, "Y")])
    form = ticket(6, [lane("A", "X"), lane("A", "Y")], day=LATE)
    status, frozen = clearing(s, "move", form)
    check(status, 201, "move")
    check(ordinary(s, "R", remit("late", 5, MIDDLE, ["X"]))[0], 201, "post")
    with service(["node","gateway/server.js"], BILLING_DB=str(s.file), BILLING_PYTHON=sys.executable) as fresh:
        cold = Desk(s.tenant, fresh, s.second, s.file)
        check(clearing(cold, "copy", {"transfer": "T"}), (200, frozen), "copy")
        check(cold.send("copy", {"book": "R", "ticket": "credit"})[1]["allocation"], alloc([("x",3),("y",3)]), "copy")
        for day, left, right, d, c in [(MIDDLE, 2, 2, None, None),
                                      (LATE, 1, 1, None, alloc([("x",3),("y",3)])),
                                      (LATE, 2, 2, alloc([("a",-6)]), alloc([("y",6)]))]:
            query = dict(transfer="T", day=day, fromCut=left, toCut=right)
            check(clearing(cold, "trace", query), (200, dict(query, debit=d, credit=c)), "trace")
        check(clearing(cold, "trace", dict(transfer="T", day=LATE, toCut=3)), (409, {"error":"clearing_cut"}), "trace")


def test_clearing_competing_counters_can_spend_the_unreturned_parent_only_once(request, shared_counters):
    """两个柜台用不同凭证争同一笔剩余原款，只有一笔能足额完成。败方用剩余款重交时两本簿都没有跳号。"""
    s = station(request, shared_counters)
    signed_paper(s, source_amount=10)
    forms = [ticket(7, transfer=n, debit="d"+n, credit="c"+n) for n in ("1","2")]
    results = burst([lambda i=i: clearing(s,"move",forms[i],station=i) for i in range(2)])
    check(sorted(status for status,_ in results), [201,409], "move")
    loser = next(i for i,(code,_) in enumerate(results) if code == 409)
    check(results[loser][1], {"error":"clearing_source"}, "move")
    winner = 1-loser
    check(clearing(s,"move",forms[winner],station=loser), (200,results[winner][1]), "move")
    status, last = clearing(s,"move",dict(forms[loser],amount="3"))
    check(status,201,"move")
    check((last["debit"]["serial"],last["credit"]["serial"]),(3,2),"move")


def test_clearing_ordinary_leg_numbers_and_cross_version_replay_keep_their_issuers(request, shared_counters):
    """已签普通来款不能冒作本批右联。更换当地联号后，旧机换别名并调整签条顺序可重印原联，改签限则冲突。"""
    s = station(request, shared_counters)
    signed_paper(s, [row("x", 20, "X"), row("y", 20, "Y")])
    check(ordinary(s,"R",remit("credit",6,MIDDLE,["X","Y"]))[0],201,"post")
    form = ticket(6,[lane("A","X"),lane("A","Y")])
    check(clearing(s,"move",form),(409,{"error":"clearing_leg"}),"move")
    form["credit"] = "debit"
    status, original = clearing(s,"move",form)
    check(status,201,"move")
    legacy = {k:v for k,v in form.items() if k not in {"transfer","fromBook","toBook","amount"}}
    legacy.update(account=s.tenant, slip="T", left="L", right="R",minor="6",routes=form["routes"][::-1])
    check(s.second("POST","/clearing/v1/move",legacy),(200,original),"move")
    check(s.second("POST","/clearing/v1/move",{**legacy,"amount":"6"}),(422,{"error":"clearing_packet"}),"move")
    check(s.second("POST","/clearing/v2/copy",{"namespace":s.tenant,"voucher":"T"}),(200,original),"copy")
    check(clearing(s,"move",{**form,"routes":[lane("A","X",5),lane("A","Y")]}),(409,{"error":"clearing_conflict"}),"move")
