from action_grants import actions
from role_catalog import resolve
from role_graph import bases


def expand_roles(roles, catalog):
    pending = list(reversed(roles))
    visited = set()
    result = set()
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        if not resolve(name, catalog):
            continue
        result.update(actions(name, catalog))
        pending.extend(reversed(bases(name, catalog)))
    return result
