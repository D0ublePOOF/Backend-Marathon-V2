const { write } = require('../../db/commit');
const { batch } = require('../../db/repair/batches');
const { candidates, lease } = require('../../db/repair/items');
const { issue } = require('./receipts');

function take(db, request) {
  return write(db, () => {
    if (!batch(db, request.ticket)) return [404, { error: 'batch' }];
    const rows = [];
    for (const row of candidates(db, request)) {
      const receipt = issue(row);
      if (!lease(db, { ...request, receipt, doc: row.doc, attempt: row.attempt })) continue;
      rows.push({ doc: row.doc, rev: row.revision, receipt, until: request.expires, attempt: row.attempt + 1 });
    }
    return [200, { ticket: request.ticket, rows }];
  });
}

module.exports = { take };
