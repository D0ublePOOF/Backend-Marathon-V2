function nextCode(book) {
  let code;
  do { code = 'r' + (++book.sequence).toString(36); }
  while (book.links.has(code.toLowerCase()));
  return code;
}
module.exports = { nextCode };
