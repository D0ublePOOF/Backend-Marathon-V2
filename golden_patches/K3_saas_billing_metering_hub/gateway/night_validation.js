const MAX_LONG = 9223372036854775807n;
const MAX_TIME = 253402300799;

function fieldText(body, key) {
  const value = body[key];
  if (typeof value !== 'string' || value.length === 0 || Buffer.byteLength(value, 'utf8') > 512) {
    throw new TypeError(`invalid ${key}`);
  }
  return value;
}

function unsignedLong(body, key) {
  const value = fieldText(body, key);
  if (!/^(0|[1-9][0-9]{0,18})$/.test(value) || BigInt(value) > MAX_LONG) {
    throw new TypeError(`invalid ${key}`);
  }
  return value;
}

function seconds(value, low, high) {
  if (!Number.isSafeInteger(value) || value < low || value > high) throw new TypeError('invalid lease time');
  return value;
}

function manifest(body) {
  if (!Array.isArray(body.steps) || body.steps.length < 1 || body.steps.length > 24) {
    throw new TypeError('invalid shift size');
  }
  const months = new Set();
  const tickets = new Set();
  return body.steps.map(step => {
    const period = fieldText(step, 'period');
    const ticket = fieldText(step, 'ticket');
    if (!/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(period) || period.startsWith('0000') || months.has(period) || tickets.has(ticket)) {
      throw new TypeError('invalid or repeated shift entry');
    }
    months.add(period);
    tickets.add(ticket);
    return {period, ticket, expect: unsignedLong(step, 'expect')};
  });
}

function packetFor(operation, body) {
  const identity = {tenant: fieldText(body, 'tenant'), run: fieldText(body, 'run')};
  if (operation === 'show') return identity;
  if (operation === 'submit') return {...identity, steps: manifest(body)};
  const lease = {owner: fieldText(body, 'owner'), now: seconds(body.now, 0, MAX_TIME)};
  if (operation === 'claim') return {...identity, ...lease, lease: seconds(body.lease, 1, 3600)};
  if (operation === 'tick') return {...identity, ...lease, fence: unsignedLong(body, 'fence')};
  throw new TypeError('shift operation');
}
module.exports = { packetFor };
