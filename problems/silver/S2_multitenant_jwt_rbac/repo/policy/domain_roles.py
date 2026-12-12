def local_catalog(catalog):
    roles = dict(catalog["roles"])
    roles.update(catalog.get("role_overrides", {}))
    return {**catalog, "roles": roles}
