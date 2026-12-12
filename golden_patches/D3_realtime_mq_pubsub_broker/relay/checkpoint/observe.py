def observed(row, now):
    state = row["state"]
    if state == "done":
        state = "acked"
    elif state == "leased" and now >= row["until_ms"]:
        state = "dead" if row["attempts"] >= 3 else "ready"
    if state == "ready" and row["due"] is not None and now < row["due"]:
        state = "delayed"
    return {"seq":row["seq"],"key":row["key"],"state":state,"attempt":row["attempts"],
            "generation":row["generation"],"owner":row["owner"] if state=="leased" else None,
            "until":row["until_ms"] if state=="leased" else None,"due":row["due"]}
