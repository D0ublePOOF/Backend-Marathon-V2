const { randomUUID } = require('node:crypto');

function issue() {
  return randomUUID();
}

function checked(row, owner, receipt) {
  if (!row || row.worker !== owner.worker || row.receipt !== receipt || row.state === 'queued') return false;
  if (row.state === 'leased') return owner.now < row.expires;
  // A confirmed batch may be retried after the original window, even after a restart.
  return row.state === 'published' || row.state === 'superseded';
}

module.exports = { issue, checked };
