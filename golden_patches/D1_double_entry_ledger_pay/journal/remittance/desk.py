from errors import Rejected
from . import contract, store, source
from .apportion import Allocation


def apply(db, raw):
    request = contract.application(raw)
    previous = store.load_roll(db, request["roll"], required=False)
    if previous is not None:
        if previous["identity"] != request:
            raise Rejected("CONFLICT")
        return previous["summary"]
    plan = store.load_document(db, "plan", request["plan"])
    parent = None
    if request["parent"] is not None:
        parent = store.load_roll(db, request["parent"])
        old = parent["identity"]
        if old["plan"] != request["plan"] or old["routes"] != request["routes"]:
            raise Rejected("LINEAGE")
    revision, history = source.material(db, request["source"], plan["merchant"])
    if parent is not None:
        source.check_prefix(parent, revision, history)
    ledger = Allocation(plan, request["routes"])
    for event in history:
        if event["kind"] == "P":
            ledger.post(event)
        else:
            ledger.reverse(event)
    result = ledger.statement(request, revision)
    store.save_roll(db, request, result, history, ledger.moves)
    return result


def compare(db, request):
    before = contract.code(request.get("before"))
    after = contract.code(request.get("after"))
    a = store.load_roll(db, before)["summary"]
    b = store.load_roll(db, after)["summary"]
    if not store.reaches(db, before, after):
        raise Rejected("LINEAGE")
    previous = {bill["id"]: bill for bill in a["bills"]}
    rows = []
    for bill in b["bills"]:
        old = previous[bill["id"]]["paid"]
        new = bill["paid"]
        if old != new:
            rows.append({"id": bill["id"], "before": old, "after": new,
                         "delta": str(int(new) - int(old))})
    return {
        "before": before, "after": after, "rows": rows,
        "applied": str(int(b["applied"]) - int(a["applied"])),
        "excess": str(int(b["excess"]) - int(a["excess"])),
    }


def dispatch(db, request):
    op = request["op"]
    if op == "remitAdvice":
        from .advice import reconcile
        return reconcile(db, request)
    if op == "remitMandate":
        value = contract.mandate(request)
        return store.deposit(db, "plan", value["plan"], value)
    if op == "remitArchive":
        value = contract.archive(request)
        return store.deposit(db, "tape", value["tape"], value)
    if op == "remitApply":
        return apply(db, request)
    if op == "remitRead":
        return store.load_roll(db, contract.code(request.get("roll")))["summary"]
    if op == "remitTrace":
        roll = contract.code(request.get("roll"))
        ref = contract.code(request.get("ref"))
        from .tracing import trace
        return trace(store.load_roll(db, roll), ref)
    if op == "remitCompare":
        return compare(db, request)
    raise Rejected("INVALID")
