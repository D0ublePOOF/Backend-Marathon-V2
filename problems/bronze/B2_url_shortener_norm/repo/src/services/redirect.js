const { lookupKey } = require('../domain/alias');
const { isRetired } = require('../domain/lifetime');
const { record } = require('../store/counters');
const { expiryResult } = require('../domain/expiry_result');
const { missingLink } = require('../domain/missing_link');

function resolve(book, raw, now) {
  const key = lookupKey(raw);
  const link = book.links.get(key);
  if (!link) return missingLink();
  record(book, key, now);
  if (isRetired(link, now)) return expiryResult();
  return [302, link.target];
}
module.exports = { resolve };
