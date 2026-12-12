function rememberAlias(book, key, link) {
  if (!book.aliases) book.aliases = new Map();
  book.links.set(key, link);
  book.aliases.set(key, link.code);
}
module.exports = { rememberAlias };

