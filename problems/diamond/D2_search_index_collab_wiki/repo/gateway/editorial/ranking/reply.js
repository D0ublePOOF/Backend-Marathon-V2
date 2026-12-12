const {wordExcerpt} = require('./position');

function adapt(hit, rows, policy) {
  const {id,rev,body} = rows.get(hit.ref);
  return {id,rev, score: Number(hit.score.toFixed(8)), excerpt: wordExcerpt(body, policy)};
}
module.exports = {adapt};
