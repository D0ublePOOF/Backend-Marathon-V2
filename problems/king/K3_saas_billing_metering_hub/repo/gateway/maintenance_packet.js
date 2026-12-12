const operations = new Set(['review', 'reconcile', 'reopen']);

function decode(op, body) {
  if (!operations.has(op)) throw new TypeError('review operation');
  const packet = {...body};
  if (typeof packet.ticket === 'string') packet.ticket = String(Number(packet.ticket));
  if (packet.expect !== undefined) packet.expect = Number(packet.expect);
  return packet;
}
module.exports = { decode };
