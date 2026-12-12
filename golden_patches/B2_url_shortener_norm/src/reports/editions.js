const { isRetired } = require('../domain/lifetime');
const { lookupKey } = require('../domain/alias');
const { totals } = require('../store/counters');
const { snapshot } = require('./audit');
function edition(book, code) {
  let key;
  try {
    key = lookupKey(code);
  } catch (error) {
    if (error.message !== 'invalid_alias') throw error;
    return undefined;
  }
  const link = book.links.get(key);
  if (!link) return undefined;
  return snapshot(link, totals(book, key));
}
function inspectCard(book, key, at) {
  const link = book.links.get(key);
  return link && { link, retired: isRetired(link, at) };
}
module.exports = { edition, inspectCard };
