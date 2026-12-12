def manifest(ticket):
    batches = {}
    for item in ticket["attachments"]:
        batches.setdefault(item["round_no"], []).append(item["filename"])
    return [{"round": rnd, "files": files, "count": len(files)}
            for rnd, files in sorted(batches.items())]
