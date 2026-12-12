from collections import Counter
from hmac import compare_digest

from ..errors import DomainError
from ..recount.certificate import seal
from ..recount.compare import compare

BUCKETS = ('sale','return','settlement','move')


def valid(predicate, error='inconsistent_handoff'):
    if not predicate:
        raise DomainError(error)


def _stock(rows):
    movement = Counter()
    for row in rows:
        warehouse = row['warehouse']
        movement[warehouse] += row['units']
    return dict(movement)


def _sales(rows):
    documents = {}
    for row in rows:
        key = row['doc']
        valid(key not in documents and 0 <= row['returned'] <= row['units'])
        valid(row['units'] > 0 and int(row['total']) >= 0)
        documents[key] = row
    return documents


def _returns(rows, docs):
    refund_quantity, refund_value = Counter(), Counter()
    returned = set()
    for row in rows:
        ref, doc = row['ref'], row['doc']
        valid(ref not in returned and doc in docs)
        valid(row['units'] > 0 and int(row['amount']) >= 0)
        refund_quantity[doc] += row['units']
        refund_value[doc] += int(row['amount'])
        returned.add(ref)
    for doc, origin in docs.items():
        valid(refund_quantity[doc] == origin['returned'] and refund_value[doc] <= int(origin['total']))
        if refund_quantity[doc] == origin['units']:
            valid(refund_value[doc] == int(origin['total']))
    return returned, sum(refund_value.values())


def _settlements(rows, returned, stock, revision):
    seen = set()
    for row in rows:
        ref, destination = row['ref'], row['destination']
        valid(ref in returned and ref not in seen and destination in stock and 1 <= row['revision'] <= revision)
        value = int(row['variance'])
        valid(str(value) == row['variance'])
        seen.add(ref)


def _observed_scans(rows):
    observed = {}
    names = set()
    for row in rows:
        name = row['warehouse']
        valid(isinstance(name,str) and 0 < len(name) <= 128 and name not in names)
        names.add(name)
        value = row['observed']
        if value is not None:
            valid(isinstance(value,str) and value.isascii() and value.isdecimal() and len(value) <= 19)
            quantity = int(value)
            valid(value == str(quantity) and quantity < 2**63)
            observed[name] = quantity
    return observed


def _check_recount(engine,tenant,packet,recount,stock):
    revision = packet['revision']
    valid((recount['packet'],recount['revision']) == (packet['packet'],revision), 'handoff_conflict')
    observed = _observed_scans(recount['rows'])
    report = list(compare(stock,observed))
    columns = ('warehouse','expected','observed','difference','kind')
    valid([row.wire() for row in report] == [tuple(row[name] for name in columns) for row in recount['rows']])
    valid(recount['total_expected'] == str(sum(stock.values())))
    valid(recount['total_observed'] == str(sum(observed.values())))
    disposition = 'differences' if any(row.kind != 'aligned' for row in report) else 'matched'
    valid(recount['state'] == disposition)
    expected = seal(engine,tenant,packet['packet'],recount['recount'],revision,report)
    valid(compare_digest(recount['digest'],expected))


def verify(engine,tenant,packet,recount,rows):
    grouped = {key:[] for key in BUCKETS}
    previous_bucket = 0
    for ordinal, row in enumerate(rows, 1):
        kind = row['bucket']
        valid(row['ordinal'] == ordinal and kind in grouped and BUCKETS.index(kind) >= previous_bucket)
        previous_bucket = BUCKETS.index(kind)
        grouped[kind].append(row['record'])
    stock = _stock(grouped['move'])
    valid(stock == packet['stock'] and all(value >= 0 for value in stock.values()))
    docs = _sales(grouped['sale'])
    returned, credit = _returns(grouped['return'],docs)
    _settlements(grouped['settlement'],returned,stock,packet['revision'])
    exact = sum(int(row['total']) for row in docs.values()) - credit
    valid(str(exact) == packet['net'])
    valid(packet['posting_count'] == len(docs) + len(returned))
    _check_recount(engine,tenant,packet,recount,stock)
