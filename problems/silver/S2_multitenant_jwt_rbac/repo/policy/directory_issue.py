from collections.abc import Mapping


def read_issue(value):
    if not isinstance(value, Mapping):
        raise ValueError("issue must be a mapping")
    member, catalog = value["member"], value["catalog"]
    if not isinstance(member, Mapping) or not isinstance(catalog, Mapping):
        raise ValueError("directory issue incomplete")
    return member, catalog
