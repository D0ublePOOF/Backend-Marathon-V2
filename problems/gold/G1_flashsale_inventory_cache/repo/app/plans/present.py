from app.plans.codec import decode


def stage_state(row):
    return {"sku": row["sku"], "sheet": row["sheet"], "revision": row["proposed_revision"],
            "state": row["state"], "station": row["station"], "created_at": row["created_at"],
            "expires_at": row["deadline"], "classified_at": row["classified_at"],
            "confirmation": decode(row["result"])}
