const { search } = require('../../search');

function coveringHit(db, doc, rev, text, at, word) {
  if (typeof word !== 'string') return null;
  return search(db,word).find(row => row.id === doc) ?? null;
}
module.exports = { coveringHit };
