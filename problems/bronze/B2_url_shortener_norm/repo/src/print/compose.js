const { displayCode, lookupKey } = require('../domain/alias');
const { inspectCard } = require('../reports/editions');
const { printRow } = require('./rows');
const { tally } = require('./totals');

function compose(book, { codes, at }) {
  const rows = [];
  const seen = new Set();
  for (const input of codes) {
    if (typeof input !== 'string') throw new Error('invalid_code');
    const code = displayCode(input);
    const key = lookupKey(code);
    if (seen.has(key)) continue;
    seen.add(key);
    rows.push(printRow(code, inspectCard(book, key, at)));
  }
  return { rows, totals: tally(rows) };
}
module.exports = { compose };
