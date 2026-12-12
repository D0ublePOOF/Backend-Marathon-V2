function issue(row) {
  // Version one printer firmware retains the position as a reprint identifier.
  return String(row.position);
}

function checked(row, owner, receipt) {
  return row && row.worker === owner.worker && row.receipt === receipt && row.state !== 'queued';
}

module.exports = { issue, checked };
