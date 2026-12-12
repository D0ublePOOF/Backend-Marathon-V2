function accounts(values) {
  const rows = new Set();
  for (const id of values) {
    if (typeof id !== 'string' || !id || id.trim() !== id) throw new Error('invalid account directory entry');
    rows.add(id.normalize('NFC'));
  }
  return rows;
}
function enrolled(directory, req, legacy) {
  const value = req.get(legacy ? 'x-customer' : 'x-api-key');
  return typeof value === 'string' && directory.has(value.normalize('NFC'));
}
module.exports = { accounts, enrolled };
