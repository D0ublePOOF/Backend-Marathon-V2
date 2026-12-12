const { URL } = require('node:url');

function targetAddress(raw) {
  const value = new URL(raw);
  if (!['http:', 'https:'].includes(value.protocol) || value.username || value.password) {
    throw new Error('unsupported_target');
  }
  value.hash = '';
  value.searchParams.sort();
  const display = value.toString();
  return { display, identity: display.toLowerCase() };
}

module.exports = { targetAddress };
