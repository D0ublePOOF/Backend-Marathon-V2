const { lookupKey } = require('../domain/alias');
const { isRetired } = require('../domain/lifetime');
const { record } = require('../store/counters');
const { count } = require('./visit');
const { redirectResult } = require('../domain/redirect_result');
const { expiryResult } = require('../domain/expiry_result');
const { missingLink } = require('../domain/missing_link');

function resolve(book, raw, now) {
  let key;
  try {
    key = lookupKey(raw);
  } catch (error) {
    if (error.message !== 'invalid_alias') throw error;
    return missingLink();
  }
  const link = book.links.get(key);
  if (!link) return missingLink();
  if (isRetired(link, now)) return expiryResult();
  record(book, key, now);
  count(book, key, now);
  const redirect = redirectResult(link.target);
  return [redirect.status, redirect.location];
}
module.exports = { resolve };
