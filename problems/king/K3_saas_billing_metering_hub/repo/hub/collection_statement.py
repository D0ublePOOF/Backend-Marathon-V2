import json
from collection_payments import for_plan


def statement(db, tenant, plan):
    receipt = json.loads(plan["receipt"])
    paid = sum(int(row["minor"]) for row in for_plan(db, tenant, plan["plan"]))
    return {"plan": plan["plan"], "paid": str(paid), "outstanding": str(int(receipt["principal"]) - paid)}
