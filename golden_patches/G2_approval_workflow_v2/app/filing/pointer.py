import re
from app.filing.excerpt_errors import ExcerptError


def resolve(root, path):
    if not isinstance(path, str) or (path and not path.startswith("/")) or re.search(r"~(?![01])", path):
        raise ExcerptError(400, "Invalid archive pointer")
    value = root
    for component in path.split("/")[1:]:
        key = component.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", key) and len(key) <= len(str(len(value))) and int(key) < len(value):
            value = value[int(key)]
        else:
            raise ExcerptError(404, "Archive section does not contain this path")
    return value
