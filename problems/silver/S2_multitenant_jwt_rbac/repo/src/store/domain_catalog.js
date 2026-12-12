function domainCatalog(snapshot, tenant) {
  const office = Object.hasOwn(snapshot.tenants, tenant) ? snapshot.tenants[tenant] : undefined;
  return { ...snapshot.catalog, role_overrides: office?.role_overrides ?? {} };
}
module.exports = { domainCatalog };
