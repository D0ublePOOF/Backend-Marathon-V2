const { limit, object, string, whole } = require('./scalars');

function ownerPacket(ticket, input) {
  if (!object(input) || !string(ticket, 128) || !string(input.worker) || !whole(input.now, 0, 4_000_000_000_000)) return null;
  return { ticket, worker: input.worker, now: input.now };
}

function takePacket(ticket, input) {
  const owner = ownerPacket(ticket, input);
  if (!owner || !whole(input.count, 1, limit) || !whole(input.lease, 1, 300_000)) return null;
  return { ...owner, count: input.count, expires: owner.now + input.lease };
}

function finishPacket(ticket, input) {
  const owner = ownerPacket(ticket, input);
  if (!owner || !Array.isArray(input.rows) || !whole(input.rows.length, 1, limit)) return null;
  const seen = new Set(), rows = [];
  for (const row of input.rows) {
    if (!object(row) || !string(row.doc) || !string(row.receipt) || seen.has(row.doc)) return null;
    seen.add(row.doc);
    rows.push({ doc: row.doc, receipt: row.receipt });
  }
  return { ...owner, rows };
}

function pagePacket(ticket, query) {
  const pattern = /^(0|[1-9][0-9]*)$/;
  const count = Number(query.limit ?? 10), offset = Number(query.offset ?? 0);
  if (!string(ticket, 128) || !pattern.test(query.limit ?? '10') || !pattern.test(query.offset ?? '0')
      || !whole(count, 1, 30) || !whole(offset, 0, 100)) return null;
  return { ticket, count, offset };
}

module.exports = { takePacket, finishPacket, pagePacket };
