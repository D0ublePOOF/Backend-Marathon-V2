import json
from collection_payments import for_plan


def statement(db, tenant, plan):
    receipt = json.loads(plan["receipt"])
    paid = 0
    payments = []
    for row in for_plan(db, tenant, plan["plan"]):
        payments.append({"payment": row["reference"], "minor": row["minor"], "reversed": bool(row["reversed"])})
        if not row["reversed"]:
            paid += int(row["minor"])
    remaining = []
    credit = paid
    for row in receipt["installments"]:
        amount = int(row["minor"])
        applied = min(credit, amount)
        remaining.append(str(amount - applied))
        credit -= applied
    return {"plan": plan["plan"], "paid": str(paid), "outstanding": str(int(receipt["principal"]) - paid),
            "remaining": remaining, "payments": payments}
