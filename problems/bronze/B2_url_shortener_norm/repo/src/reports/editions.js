const { lookupKey } = require('../domain/alias');
const { totals } = require('../store/counters');
function edition(book, code) {
  const link = book.links.get(lookupKey(code));
  return link && { code: link.code, ...totals(book, lookupKey(link.code)) };
}
function inspectCard(book, key, at) {
  const [status] = require('../services/redirect').resolve(book, key, at);
  const link = book.links.get(key);
  return link && { link, retired: status === 410 };
}
module.exports = { edition, inspectCard };
