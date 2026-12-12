const lunr = require('../../../vendor/lunr/load');

function run(index, query) {
  try {
    return { rows: index.search(query) };
  } catch (err) {
    if (err instanceof lunr.QueryParseError) return { error: 'query' };
    throw err;
  }
}
module.exports = {run};
