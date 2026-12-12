const { InputError } = require('../validation');

const decimal = /^[0-9]{1,30}$/u;
const yuan = /^(-?)([0-9]{1,28})(?:\.([0-9]{1,2}))?$/u;

function revision(text) {
  if (typeof text !== 'string' || !decimal.test(text)) throw new InputError();
  return BigInt(text);
}

function amount(text) {
  if (typeof text !== 'string') throw new InputError();
  const parts = yuan.exec(text);
  if (parts === null) throw new InputError();
  const fraction = (parts[3] || '').padEnd(2,'0');
  const unsigned = BigInt(parts[2]) * 100n + BigInt(fraction);
  return parts[1] === '-' ? -unsigned : unsigned;
}

function advance(total, movement, control) {
  const after = total + movement;
  if (after !== amount(control)) throw new InputError();
  return after;
}

function movement(row, merchant, rev) {
  if (!row || typeof row !== 'object' || Array.isArray(row)) throw new InputError();
  const change = amount(row.yuan);
  if (change === 0n) throw new InputError();
  if (change > 0n && row.original != null) throw new InputError();
  if (change < 0n && (typeof row.original !== 'string' || row.original.length === 0)) {
    throw new InputError();
  }
  return {
    event: {
      rev:rev.toString(),
      ref:row.bill,
      from:row.drawer,
      to:merchant,
      kind:change > 0n ? 'P' : 'R',
      principal:(change > 0n ? change : -change).toString(),
      origin:row.original ?? null,
    },
    change,
  };
}

function cashTape(raw) {
  if (!Array.isArray(raw.rows)) throw new InputError();
  const through = revision(raw.last);
  let rev = revision(raw.base);
  if (rev > through) throw new InputError();
  let total = 0n;
  const events = [];
  for (const row of raw.rows) {
    if (!row || typeof row !== 'object') throw new InputError();
    const gap = revision(row.gap);
    if (gap === 0n || rev + gap > through) throw new InputError();
    rev += gap;
    const next = movement(row, raw.counter, rev);
    total = advance(total, next.change, row.control);
    events.push(next.event);
  }
  return {
    op:'remitArchive',
    tape:raw.cassette,
    merchant:raw.counter,
    revision:through.toString(),
    events,
  };
}

module.exports = {cashTape};
