function available(snapshot) {
  return Boolean(snapshot && snapshot.catalog && snapshot.tenants);
}
module.exports = { available };
