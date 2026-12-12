const {isDeepStrictEqual} = require('node:util');

function record(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function readField(row, name, alias, decode = value => value) {
  const primary = Object.hasOwn(row, name);
  const imported = alias && Object.hasOwn(row, alias);
  if (!primary && !imported) return;
  const value = decode(primary ? row[name] : row[alias]);
  if (primary && imported && !isDeepStrictEqual(value, decode(row[alias]))) {
    throw Error('conflicting values for ' + name);
  }
  row[name] = value;
  if (imported) delete row[alias];
}

function textId(value) {
  if (typeof value === 'string' && /^\d+$/.test(value)) return String(Number(value));
  return value;
}
function cargo(version, input) {
  if (!Array.isArray(input)) return input;
  const rows = input.map(entry => {
    if (!record(entry)) return entry;
    const row = {...entry};
    const v1 = version === 'v1';
    readField(row, 'line', v1 ? 'ref' : 'row_id', textId);
    readField(row, 'ticket', v1 ? 'purchase' : 'purchase_id', textId);
    readField(row, 'offset', v1 ? 'start' : 'first_piece');
    readField(row, 'units', v1 ? 'qty' : 'piece_count');
    if (v1 && (Object.hasOwn(row, 'depot') || Object.hasOwn(row, 'batch'))) {
      if (!Object.hasOwn(row, 'depot') || !Object.hasOwn(row, 'batch')) throw Error('incomplete lot');
      const lot = [textId(row.depot), textId(row.batch)];
      if (Object.hasOwn(row, 'lot') && !isDeepStrictEqual(row.lot, lot)) throw Error('conflicting lot');
      row.lot = lot;
      delete row.depot;
      delete row.batch;
    } else if (!v1) {
      readField(row, 'lot', 'location');
    }
    return row;
  });
  if (rows.every(row => record(row) && typeof row.line === 'string')) {
    rows.sort((a, b) => Buffer.compare(Buffer.from(a.line), Buffer.from(b.line)));
  }
  return rows;
}

function schedule(version, input) {
  if (!Array.isArray(input)) return input;
  return input.map(entry => {
    if (!record(entry)) return entry;
    const row = {...entry};
    readField(row, 'voucher', version === 'v1' ? 'payment' : 'voucher_id', textId);
    readField(row, 'lines', version === 'v1' ? 'priority' : 'line_order',
              value => Array.isArray(value) ? value.map(textId).sort() : value);
    return row;
  }).sort((a, b) => String(a?.voucher).localeCompare(String(b?.voucher)));
}

module.exports = {cargo, schedule, readField, record};
