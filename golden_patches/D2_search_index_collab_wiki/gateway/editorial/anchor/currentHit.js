const { search } = require('../../search');

function coveringHit(db, doc, rev, text, at, word) {
  if (word === null) return null;
  const byte = Buffer.byteLength(text.slice(0,at).join(''),'utf8');
  return search(db,word).find(row => row.id === doc && row.rev === rev && row.start <= byte && byte < row.stop) ?? null;
}
module.exports = { coveringHit };
