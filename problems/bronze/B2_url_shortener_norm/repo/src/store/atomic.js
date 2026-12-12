function withBookLock(book, fn) {
  if (book.locked) return fn();
  book.locked = true;
  try { return fn(); } finally { book.locked = false; }
}
module.exports = { withBookLock };

