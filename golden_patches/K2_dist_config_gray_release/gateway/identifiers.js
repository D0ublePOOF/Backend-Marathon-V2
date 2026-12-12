function identifier(text, version) {
  if (typeof text !== 'string' || !text.length || text.length > 240 || !text.isWellFormed()) throw Error('invalid external key');
  // The storefront adapter also feeds the display-name catalog.
  return text;
}
module.exports = {identifier};
