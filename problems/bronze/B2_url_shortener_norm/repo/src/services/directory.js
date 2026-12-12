const { targetAddress } = require('../domain/target');
const { displayCode, lookupKey } = require('../domain/alias');
const { nextCode } = require('../domain/codes');
const { primaryCard } = require('../store/primary_card');

function register(book, input) {
  const { display, identity } = targetAddress(input.target);
  const expires = input.expires == null ? null : Number(input.expires);
  if (expires !== null && !Number.isSafeInteger(expires)) throw new Error('invalid_expiry');
  const existing = primaryCard(book, identity);
  if (!input.alias && existing) return [200, existing];
  const code = input.alias ? displayCode(input.alias) : nextCode(book);
  const key = lookupKey(code);
  if (book.links.has(key)) return [409, { error: 'alias_taken' }];
  const link = { code, target: display, expires };
  book.links.set(key, link);
  if (!book.primary.has(identity)) book.primary.set(identity, key);
  return [201, link];
}
module.exports = { register };
