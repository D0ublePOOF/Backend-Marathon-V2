const { integer } = require('./filters');

function fromCounter(query) {
  return {
    after: integer(query.since ?? '0', 0, Number.MAX_SAFE_INTEGER, 'counter cursor'),
    limit: integer(query.rows ?? '20', 1, 100, 'counter page size'),
    kind: 'settlement',
  };
}

function present(page) {
  return { since: page.cursor, truncated: page.more, tickets: page.rows.map(row => ({
    pick: row.subject, previous: row.detail.previous, outcome: row.detail.state, units: row.detail.qty,
  })) };
}

module.exports = { fromCounter, present };
