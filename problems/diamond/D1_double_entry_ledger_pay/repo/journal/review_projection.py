import review_store as store


def receipt(db, item):
    result = {key: item[key] for key in ("batch", "upload", "review", "comment")}
    result["revision"] = str(item["revision"])
    result["dispositions"] = store.lines(db, item["batch"], item["upload"])
    result["carried"] = sum(line["result"] == "carry" for line in result["dispositions"])
    return result
