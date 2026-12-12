const { item } = require('../../db/repair/items');
const { revision } = require('../../db/handoff');
const { coverage } = require('../../db/index_stamp');
const { indexRecovery, NativeIndexError } = require('../native');
const { checked } = require('./receipts');

function preflight(db, job, request) {
  const work = [];
  for (const { doc, receipt } of request.rows) {
    const row = item(db, job.ticket, doc);
    if (!checked(row, request, receipt)) return { work: [], error: 'lease', doc };
    work.push(row);
  }
  return { work };
}

function prepare(db, binary, job, request) {
  const prepared = preflight(db, job, request);
  if (prepared.error) return prepared;
  try {
    return { work: prepared.work.map(row => {
      if (row.state !== 'leased' || coverage(db, row.doc).rev !== row.revision) return { row };
      const edition = revision(db, row.doc, row.revision);
      const terms = edition.retired ? [] : indexRecovery(binary, edition.body, row.revision, job.dialect);
      return { row, terms, retired: edition.retired };
    }) };
  } catch (err) {
    if (!(err instanceof NativeIndexError)) throw err;
    return { work: [], error: 'indexer' };
  }
}

module.exports = { prepare };
