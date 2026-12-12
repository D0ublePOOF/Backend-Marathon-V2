function ledger(book, key) {
  if (!book.ledger) book.ledger = new Map();
  if (!book.ledger.has(key)) book.ledger.set(key, { created: 0, clicks: 0 });
  return book.ledger.get(key);
}
module.exports = { ledger };

