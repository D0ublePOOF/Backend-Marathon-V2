const OPERATIONS = {
  review: ['tenant', 'period'],
  reconcile: ['tenant', 'period', 'ticket', 'expect'],
  reopen: ['tenant', 'period', 'ticket', 'expect', 'id', 'replacement'],
};

function decode(op, body) {
  if (!Object.hasOwn(OPERATIONS, op) || !body || typeof body !== 'object' || Array.isArray(body)) {
    throw new TypeError('review operation');
  }
  const packet = {};
  for (const field of OPERATIONS[op]) {
    if (!Object.hasOwn(body, field) || typeof body[field] !== 'string' || body[field].length === 0) {
      throw new TypeError(`missing ${field}`);
    }
    packet[field] = body[field];
  }
  if (!/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(packet.period) || packet.period.startsWith('0000')) {
    throw new TypeError('review period');
  }
  if (packet.expect !== undefined && (!/^(0|[1-9][0-9]{0,18})$/.test(packet.expect) ||
      BigInt(packet.expect) > 9223372036854775807n)) {
    throw new TypeError('review expectation');
  }
  return packet;
}
module.exports = { decode };
