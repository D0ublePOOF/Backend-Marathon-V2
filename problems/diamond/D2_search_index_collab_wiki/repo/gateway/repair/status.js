const { batch, summary } = require('../../db/repair/batches');
const { page } = require('../../db/repair/items');

function view(db, job, offset = 0, count = 10) {
  const counts = summary(db, job.ticket);
  const total = Object.values(counts).reduce((sum, value) => sum + value, 0);
  const rows = page(db, job.ticket, offset, count).map(row => ({
    doc: row.doc, rev: row.revision, state: row.state, attempt: row.attempt, until: row.expires,
  }));
  return { ticket: job.ticket, coordinates: job.dialect === 'byte' ? 'octets' : 'characters', total,
    counts, rows, next: offset + rows.length < total ? offset + rows.length : null };
}

function status(db, request) {
  const known = batch(db, request.ticket);
  if (!known) return [404, { error: 'batch' }];
  return [200, view(db, known, request.offset, request.count)];
}

module.exports = { view, status };
