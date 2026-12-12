import json
from .evidence_catalog import QUERIES as QUERY


def filing_rows(db, tenant):
    for query, bucket in (("sales", "sale"), ("returns", "return"),
                          ("settlements", "settlement"), ("moves", "move")):
        for row in db.execute(QUERY[query], (tenant,)):
            record = dict(row)
            if bucket == "settlement":
                adjustments = db.execute(
                    "SELECT response FROM settlement_amendment WHERE tenant=? AND ref=? ORDER BY revision",
                    (tenant, record["ref"]))
                stored = [json.loads(item[0]) for item in adjustments]
                if stored:
                    record["amendments"] = stored
            yield bucket, record
