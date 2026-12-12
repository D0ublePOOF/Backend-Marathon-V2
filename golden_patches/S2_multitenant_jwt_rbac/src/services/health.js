const { record, stringList, roleTable } = require('../store/role_schema');

function available(snapshot) {
  if (!record(snapshot) || !record(snapshot.catalog) || !record(snapshot.tenants)) return false;
  if (!Number.isSafeInteger(snapshot.roster) || !Number.isSafeInteger(snapshot.edition)) return false;
  const { display, roles } = snapshot.catalog;
  if (!stringList(display) || !roleTable(roles)) return false;
  for (const tenant of Object.values(snapshot.tenants)) {
    if (!record(tenant) || !Array.isArray(tenant.members)) return false;
    if (Object.hasOwn(tenant, 'role_overrides') && !roleTable(tenant.role_overrides)) return false;
    if (tenant.members.some(row => !record(row) || typeof row.user !== 'string')) return false;
  }
  return true;
}
module.exports = { available };
