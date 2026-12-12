def bases(role, catalog):
    return catalog.get("roles", {}).get(role, {}).get("includes", [])

