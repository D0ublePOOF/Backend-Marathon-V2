NAMES = {"v1": "counter", "v2": "desktop", "v3": "office"}


def station(body):
    return NAMES.get(body.get("wire_version"), "counter")
