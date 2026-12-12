const profiles = require('../imports/seal-aliases.json');

const MAX_REVISION = 9223372036854775807n;

function packet(version, operation, body) {
  if (!Object.hasOwn(profiles, version) || !body || typeof body !== 'object' || Array.isArray(body)) {
    throw new TypeError('statement request');
  }
  const fields = profiles[version];
  const required = operation === 'post' ? ['tenant', 'period', 'seal', 'expect', 'invoice'] : ['tenant', 'period', 'seal'];
  const value = {};
  for (const field of required) {
    const alias = fields[field];
    if (Object.hasOwn(body, alias) && Object.hasOwn(body, field) && body[alias] !== body[field]) {
      throw new TypeError(`conflicting ${field}`);
    }
    const source = Object.hasOwn(body, alias) ? body[alias] : body[field];
    if (typeof source !== 'string' || !source.length || Buffer.byteLength(source, 'utf8') > 512) {
      throw new TypeError(`invalid ${field}`);
    }
    value[field] = source;
  }
  if (!/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(value.period) || value.period.startsWith('0000')) {
    throw new TypeError('statement period');
  }
  if (value.expect !== undefined && (!/^(0|[1-9][0-9]{0,18})$/.test(value.expect) ||
      BigInt(value.expect) > MAX_REVISION)) throw new TypeError('statement revision');
  return value;
}
module.exports = { packet };
