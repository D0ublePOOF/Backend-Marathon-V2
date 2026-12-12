const {snapshot} = require('../../../db/editorial/corpus');
const {compile} = require('./lexicon');
const {run} = require('./query');
const {adapt} = require('./reply');

function rank(db, request) {
  return readCorpus(db, request);
}

function readCorpus(db, {query, limit, policy}) {
  const docs = snapshot(db);
  const rows = new Map(docs.map(document => [document.id, document]));
  const result = run(compile(docs, policy), query);
  if (result.error) return [422, {error: result.error}];
  return [200, {rows: result.rows.slice(0, limit).map(hit => adapt(hit, rows, policy))}];
}
module.exports = {rank};
