from certificate_data import check_origin
from errors import Rejected


def check_document(db, document):
    if int(document["total"]) != sum(int(row["balance"]) for row in document["accounts"]):
        raise Rejected("RECONCILE")
    for row in document["entries"]:
        if row["kind"] == "R" and row["origin"] != check_origin(db, row["ref"]):
            raise Rejected("RECONCILE")
