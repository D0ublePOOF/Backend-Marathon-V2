const { write } = require('../../db/commit');
const { batch } = require('../../db/repair/batches');
const { finish } = require('../../db/repair/items');
const { replaceTerms } = require('../../db/terms');
const { coverage, stamp } = require('../../db/index_stamp');
const { prepare } = require('./prepare');

function rebuild(db, binary, request) {
  const job = batch(db, request.ticket);
  if (!job) return [404, { error: 'batch' }];
  const selected = prepare(db, binary, job, request);
  return write(db, () => {
    const rows = [];
    for (const { row, terms, retired } of selected.work) {
      replaceTerms(db, row.doc, terms ?? []);
      const current = coverage(db, row.doc);
      const state = current.rev === row.revision ? 'published' : 'superseded';
      if (state === 'published' && retired !== undefined) stamp(db, row.doc, row.revision, retired);
      finish(db, { ...request, doc: row.doc, state, attempt: row.attempt, receipt: row.receipt });
      rows.push({ doc: row.doc, rev: row.revision, state });
    }
    if (selected.error) return [409, { error: 'lease', doc: selected.doc }];
    return [200, { ticket: request.ticket, rows }];
  });
}

module.exports = { rebuild };
