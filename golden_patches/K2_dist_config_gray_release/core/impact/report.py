from core import resolver
from core.errors import DomainError
from . import native


def select(plan, slot):
    bucket, candidate = slot
    if candidate != (bucket < plan["weight"]):
        raise DomainError("invalid_impact_frame", 503)
    release = plan["candidate"] if candidate and plan["candidate"] is not None else plan["stable"]
    return {"bucket": bucket, "release": release}


def changed_keys(before, after, prefix=""):
    result = []
    for key in before.keys() | after.keys():
        segment = key.replace("~", "~0").replace("/", "~1")
        path = prefix + "/" + segment
        if key not in before or key not in after:
            result.append(path)
            continue
        a, b = before[key], after[key]
        if isinstance(a, dict) and isinstance(b, dict):
            result.extend(changed_keys(a, b, path))
        elif a != b or type(a) is not type(b):
            result.append(path)
    return sorted(result, key=lambda key: key.encode("utf-8"))


def compare(db, engine, tenant, source, target, subjects, environment, application):
    cache = {}

    def values(release):
        if release not in cache:
            cache[release] = resolver.assemble(db, tenant, release, environment, application)
        return cache[release]

    result = []
    for subject, (left, right) in zip(subjects, native.compare(engine, source, target, subjects), strict=True):
        before = select(source, left)
        after = select(target, right)
        delta = changed_keys(values(before["release"]), values(after["release"]))
        result.append({"subject": subject, "before": before, "after": after, "changed": delta})
    return result
