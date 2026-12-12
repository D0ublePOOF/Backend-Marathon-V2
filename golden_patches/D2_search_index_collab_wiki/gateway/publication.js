const { replaceTerms } = require('../db/terms');
const { stamp } = require('../db/index_stamp');

function publishIndex(db, doc, revision, retired, terms) {
  if (!db.isTransaction) throw new Error('A concordance needs an edition transaction');
  replaceTerms(db, doc, terms);
  stamp(db, doc, revision, retired);
}

module.exports = { publishIndex };
