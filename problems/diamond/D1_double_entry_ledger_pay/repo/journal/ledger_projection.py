def detail(record, postings):
    return {"revision": str(record["revision"]), "ref": record["ref"], "kind": record["kind"],
            "from": record["payer"], "to": record["payee"], "amount": str(record["amount"]),
            "fee": str(record["fee"]), "origin": record["origin"],
            "legs": [{"position": row["position"], "account": row["account"], "delta": str(row["delta"])}
                     for row in postings]}
