function rememberTarget(book, identity, key) {
  if (!book.primary.has(identity)) book.primary.set(identity, key);
}
module.exports = { rememberTarget };

