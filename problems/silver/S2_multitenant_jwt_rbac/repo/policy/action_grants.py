def actions(role, catalog):
    return catalog.get("roles", {}).get(role, {}).get("actions", [])

