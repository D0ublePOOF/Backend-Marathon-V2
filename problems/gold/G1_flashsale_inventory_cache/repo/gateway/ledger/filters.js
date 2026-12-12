const categories = new Set(['registration', 'balance', 'reservation', 'settlement', 'handover', 'plan']);

function integer(value, min, max, label) {
  if (typeof value !== 'string' || !/^(?:0|[1-9][0-9]*)$/.test(value)) {
    throw Object.assign(new Error(`Invalid ${label}`), { status: 422 });
  }
  const parsed = Number(value);
  if (!Number.isSafeInteger(parsed) || parsed < min || parsed > max) {
    throw Object.assign(new RangeError(`Invalid ${label}`), { status: 422 });
  }
  return parsed;
}

function select(query) {
  const after = integer(query.after ?? '0', 0, Number.MAX_SAFE_INTEGER, 'ledger cursor');
  const limit = integer(query.limit ?? '25', 1, 100, 'ledger page size');
  const kind = query.kind ?? null;
  if (kind !== null && !categories.has(kind)) {
    throw Object.assign(new Error('Invalid posting category'), { status: 422 });
  }
  return { after, limit, kind };
}

module.exports = { select, integer };
