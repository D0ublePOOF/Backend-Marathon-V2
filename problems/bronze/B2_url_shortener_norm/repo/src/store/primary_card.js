function primaryCard(book, identity) {
  const key = book.primary.get(identity);
  if (key === undefined) return undefined;
  return book.links.get(key);
}
module.exports = { primaryCard };
