const { URL } = require('node:url');
const { orderedQuery } = require('./query');
const { identityParts } = require('./identity');
const { targetKey } = require('./target_key');

function targetAddress(raw) {
  const value = new URL(raw);
  if (!['http:', 'https:'].includes(value.protocol) || value.username || value.password) {
    throw new Error('unsupported_target');
  }
  value.hash = '';
  const query = orderedQuery(value.searchParams);
  value.search = query ? `?${query}` : '';
  const display = value.toString();
  const parts = identityParts(value);
  return {
    display,
    identity: targetKey(parts),
  };
}

module.exports = { targetAddress };
