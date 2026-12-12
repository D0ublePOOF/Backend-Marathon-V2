const { targetAddress } = require('../domain/target');
const { displayCode, lookupKey } = require('../domain/alias');
const { nextCode } = require('../domain/codes');
const { primaryCard } = require('../store/primary_card');
const { expiresAt } = require('../domain/expiry');
const { validateLinkInput } = require('./validation');
const { rememberAlias } = require('../store/alias_index');
const { rememberTarget } = require('../store/target_index');
const { withBookLock } = require('../store/atomic');

function register(book, input) {
  return withBookLock(book, () => {
    validateLinkInput(input);
    const { display, identity } = targetAddress(input.target);
    const expires = expiresAt(input.expires);
    const explicit = input.alias !== null && input.alias !== undefined;
    if (!explicit) {
      const primary = primaryCard(book, identity);
      if (primary) return [200, primary];
    }
    if (explicit && typeof input.alias !== 'string') throw new Error('invalid_alias');
    const code = explicit ? displayCode(input.alias) : nextCode(book);
    const key = lookupKey(code);
    if (book.links.has(key) || book.aliases?.has(key)) {
      return [409, { error: 'alias_taken' }];
    }
    const link = { code, target: display, expires };
    rememberAlias(book, key, link);
    rememberTarget(book, identity, key);
    return [201, link];
  });
}
module.exports = { register };
