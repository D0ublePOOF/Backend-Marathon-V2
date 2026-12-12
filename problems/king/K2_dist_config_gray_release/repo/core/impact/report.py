from core import resolver
from . import native


def compare(db, engine, tenant, source, target, subjects, environment, application):
    result = []
    before = resolver.assemble(db, tenant, source["stable"], environment, application)
    after = resolver.assemble(db, tenant, target["stable"], environment, application)
    for subject, (left, right) in zip(subjects, native.compare(engine, source, target, subjects)):
        result.append({"subject":subject,"before":{"bucket":left[0],"release":source["stable"]},
            "after":{"bucket":right[0],"release":target["stable"]},"changed":sorted(before.keys() ^ after.keys())})
    return result
