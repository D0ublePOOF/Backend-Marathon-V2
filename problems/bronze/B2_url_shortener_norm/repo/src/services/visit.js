const { ledger } = require('../store/ledger');
function count(book, key, at) {
  const row = ledger(book, key);
  row.clicks += 1;
  row.lastAt = Number(at);
  return row;
}
module.exports = { count };

