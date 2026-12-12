import json
import seal_queries


def read(db, tenant, ident):
    row = seal_queries.read(db, tenant, ident)
    if row is None:
        return None
    return row['period'], row['signature'], json.loads(row['statement'])


def signature(data):
    return json.dumps([data['period'], data['invoice']], ensure_ascii=False, separators=(',', ':'))


def save(db, tenant, data, statement):
    seal_queries.save(db, tenant, data['period'], data['seal'], signature(data), json.dumps(statement, ensure_ascii=False))
