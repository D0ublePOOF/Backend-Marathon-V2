def expand_roles(roles, catalog):
    codes = set()
    for name in roles:
        role = catalog["roles"].get(name, {})
        codes.update(role.get("actions", []))
        for base in role.get("includes", []):
            codes.update(catalog["roles"].get(base, {}).get("actions", []))
    return codes
