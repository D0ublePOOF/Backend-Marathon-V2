const { matching } = require('../db/term_lookup');

function search(db, word) {
  const key = word.replace(/[A-Z]/g, c => c.toLowerCase());
  const rows = matching(db, key);
  return rows.map(({ id, rev, body, start, stop }) => ({ id, rev, start, stop, match: Buffer.from(body).subarray(start, stop).toString('utf8') }));
}
module.exports = { search };
