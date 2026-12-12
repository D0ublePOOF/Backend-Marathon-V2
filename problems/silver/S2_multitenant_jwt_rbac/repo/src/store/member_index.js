function member(snapshot, tenant, user) {
  return snapshot.tenants?.[tenant]?.members?.find(row => row.user === user) || null;
}
module.exports = { member };

