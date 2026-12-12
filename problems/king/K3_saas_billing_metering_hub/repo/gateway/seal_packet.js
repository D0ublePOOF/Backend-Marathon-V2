const profiles = require('../imports/seal-aliases.json');

function packet(version, body) {
  const fields = profiles[version];
  if (!fields) throw new TypeError('statement version');
  const value = {};
  for (const [field, alias] of Object.entries(fields)) value[field] = body[alias] ?? body[field];
  return value;
}
module.exports = { packet };
