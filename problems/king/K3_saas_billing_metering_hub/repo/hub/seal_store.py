import json
import seal_queries


def get(db, tenant, ident):
    row = seal_queries.read(db, tenant, ident)
    return json.loads(row['statement']) if row is not None else None


def save(db, tenant, period, ident, statement):
    seal_queries.save(db, tenant, period, ident, 'sealed', json.dumps(statement, ensure_ascii=False))
