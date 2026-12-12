from app.assets import catalog


def selections(request):
    if request.get("preset") in ("intake","mailroom","dispatch"):
        form = catalog("excerpts/" + request["preset"])
        return sorted(set(form["paths"]))
    return request.get("paths") or []
