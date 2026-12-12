from app.assets import catalog
from app.filing.excerpt_errors import ExcerptError

PRESETS = {"intake", "mailroom", "dispatch"}


def selections(request):
    if "preset" in request:
        name = request["preset"]
        if "paths" in request or not isinstance(name, str) or name not in PRESETS:
            raise ExcerptError(400, "Choose one archive layout")
        return catalog("excerpts/" + name)["paths"]
    paths = request.get("paths")
    if not isinstance(paths, list) or not 1 <= len(paths) <= 32:
        raise ExcerptError(400, "Provide 1 to 32 archive paths")
    return paths
