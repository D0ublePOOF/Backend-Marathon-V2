def resolve(name, catalog):
    return catalog.get("roles", {}).get(name, {})

