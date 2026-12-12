import json

from .evidence_catalog import QUERIES as QUERY
from .evidence_frames import json_text


def write(db, tenant, packet, receipt, rows):
    db.execute(QUERY["insert_head"], (tenant, packet, receipt, len(rows)))
    db.executemany(QUERY["insert_row"], ((tenant, packet, ordinal, bucket, json_text(row))
                                         for ordinal, (bucket, row) in enumerate(rows, 1)))


def head(db, tenant, packet):
    return db.execute(QUERY["head"], (tenant, packet)).fetchone()


def scan(db, tenant, packet, ordinal, limit):
    return [{"ordinal": row["ordinal"], "bucket": row["bucket"], "record": json.loads(row["contents"])}
            for row in db.execute(QUERY["scan"], (tenant, packet, ordinal, limit))]
