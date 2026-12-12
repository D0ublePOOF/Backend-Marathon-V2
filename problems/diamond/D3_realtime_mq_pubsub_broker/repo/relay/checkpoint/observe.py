def observed(row, now):
    state = "acked" if row["state"]=="done" else row["state"]
    return {"seq":row["seq"],"key":row["key"],"state":state,"attempt":row["attempts"],
            "generation":row["generation"],"owner":row["owner"],"until":row["until_ms"],"due":None}
