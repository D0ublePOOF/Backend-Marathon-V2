import json

from errors import Disposition
from . import control_store as control, eventlog, operation_store, ownership, store
from .handover_result import reply
from .params import scope


def request_identity(command):
    # Retry identity carries the caller's original view even after a lease is replaced.
    return json.dumps(command, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def renew(db, row, current, command, number):
    deadline = ownership.extension(command, row["until_ms"])
    worker = command["worker"]
    token = ownership.update(db, row, current, command, worker, deadline, number)
    detail = {"previousUntil": row["until_ms"], "until": deadline, "additionalMillis": deadline - row["until_ms"]}
    return reply(row, token, deadline, number), "renewed", detail


def offer(db, row, current, command, number):
    deadline = ownership.delegation_deadline(db, current, row, command)
    recipient = command["recipient"]
    control.propose(db, current, number, recipient, deadline)
    control.set_version(db, current, number)
    proposal = {"recipient": recipient, "deadline": deadline}
    result = reply(row, row["token"], row["until_ms"], number, offer=proposal)
    return result, "offered", proposal


def accept(db, row, current, command, number):
    proposal = ownership.take_proposal(db, current, command)
    # The receiving shift inherits the existing reservation, or extends it if needed.
    deadline = max(row["until_ms"], command["now"] + command["lease"])
    worker = command["worker"]
    token = ownership.update(db, row, current, command, worker, deadline, number)
    detail = {"from": row["owner"], "until": deadline, "offerDeadline": proposal["deadline"],
              "previousUntil": row["until_ms"], "recipient": worker}
    return reply(row, token, deadline, number), "transferred", detail


def cancel(db, row, current, command, number):
    proposal = control.offer(db, current)
    if proposal is None or proposal["version"] != command["version"]:
        raise Disposition("OFFER")
    control.clear(db, current)
    control.set_version(db, current, number)
    detail = {"recipient": proposal["recipient"], "previousOfferDeadline": proposal["deadline"]}
    return reply(row, row["token"], row["until_ms"], number, offer=None), "withdrawn", detail


handlers = {"priorityRenew": renew, "priorityOffer": offer, "priorityAccept": accept, "priorityCancelOffer": cancel}


def supplied_receipt(db, ident, operation, fingerprint):
    stored = operation_store.lookup(db, ident, operation)
    if stored is None:
        return None
    if stored["identity"] != fingerprint:
        raise Disposition("CONFLICT")
    return json.loads(stored["response"])


def read_current(db, ident, command):
    row = store.delivery(db, ident, command["key"])
    if row is None:
        raise Disposition("MISSING")
    current = control.scope_row(ident, row)
    number = ownership.load(db, row, current, command)
    return row, current, number


def apply_one(db, ident, command, prepared, journal):
    row, current, number = prepared
    result, kind, detail = handlers[command["op"]](db, row, current, command, number)
    audit = {**detail, "version": number}
    eventlog.append(db, ident, row, kind, command["worker"], command["now"], {**audit, **journal})
    return result


def run(db, command):
    ident = scope(command)
    operation = command["operation"]
    fingerprint = request_identity(command)
    cached = supplied_receipt(db, ident, operation, fingerprint)
    if cached is not None:
        return cached
    prepared = read_current(db, ident, command)
    result = apply_one(db, ident, command, prepared, {})
    operation_store.save(db, ident, operation, fingerprint, result)
    return result


def batch_identity(command):
    entries = sorted(command["entries"], key=lambda row: row["key"])
    return request_identity({**command, "entries": entries})


def run_batch(db, command):
    # The caller owns one IMMEDIATE transaction, including all reads, mutations and journal entries.
    ident = scope(command)
    operation = command["operation"]
    fingerprint = batch_identity(command)
    cached = supplied_receipt(db, ident, operation, fingerprint)
    if cached is not None:
        return cached
    entries = command["entries"]
    prepared = [read_current(db, ident, entry) for entry in entries]
    recording = {"sheet": operation}
    items = [apply_one(db, ident, entry, ready, recording) for entry, ready in zip(entries, prepared)]
    response = {"operation": operation, "items": items}
    operation_store.save(db, ident, operation, fingerprint, response)
    return response
