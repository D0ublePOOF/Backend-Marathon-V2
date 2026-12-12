const { write } = require('../../db/commit');
const { batch } = require('../../db/repair/batches');
const { finish, item } = require('../../db/repair/items');
const { coverage } = require('../../db/index_stamp');
const { publishIndex } = require('../publication');
const { prepare } = require('./prepare');
const { checked } = require('./receipts');

function receiptView(row, state = row.state) {
  return { doc: row.doc, rev: row.revision, state };
}

function rebuild(db, binary, request) {
  const job = batch(db, request.ticket);
  if (!job) return [404, { error: 'batch' }];
  const selected = prepare(db, binary, job, request);
  if (selected.error === 'indexer') return [503, { error: 'indexer' }];
  if (selected.error) return [409, { error: 'lease', doc: selected.doc }];
  return write(db, () => {
    const current = [];
    for (const entry of selected.work) {
      const live = item(db, job.ticket, entry.row.doc);
      if (!checked(live, request, entry.row.receipt) || live.attempt !== entry.row.attempt) {
        return [409, { error: 'lease', doc: entry.row.doc }];
      }
      current.push({ ...entry, row: live });
    }
    const rows = current.map(({ row, terms, retired }) => {
      if (row.state !== 'leased') return receiptView(row);
      const head = coverage(db, row.doc);
      const state = head.rev === row.revision ? 'published' : 'superseded';
      if (state === 'published') publishIndex(db, row.doc, row.revision, retired, terms);
      if (!finish(db, { ...request, doc: row.doc, state, attempt: row.attempt, receipt: row.receipt })) {
        throw new Error('Lost an active repair receipt during publication');
      }
      return receiptView(row, state);
    });
    return [200, { ticket: request.ticket, rows }];
  });
}

module.exports = { rebuild };
