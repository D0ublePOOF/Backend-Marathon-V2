const { item } = require('../../db/repair/items');
const { revision } = require('../../db/handoff');
const { indexRecovery } = require('../native');
const { checked } = require('./receipts');

function prepare(db, binary, job, request) {
  const work = [];
  for (const { doc, receipt } of request.rows) {
    const row = item(db, job.ticket, doc);
    if (!checked(row, request, receipt)) return { work, error: 'lease', doc };
    const edition = revision(db, doc, row.revision);
    const terms = edition.retired ? [] : indexRecovery(binary, edition.body, row.revision, job.dialect);
    work.push({ row, terms, retired: edition.retired });
  }
  return { work };
}

module.exports = { prepare };
