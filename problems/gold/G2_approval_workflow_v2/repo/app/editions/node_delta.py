from app.editions.node_rows import node_added, node_changed, node_removed


def node_delta(before, after):
    for key, old in before.items():
        new = after.get(key)
        row = node_removed(key, old) if new is None else node_changed(key, old, new)
        if row is not None:
            yield row
    for key, new in after.items():
        if key not in before:
            yield node_added(key, new)
