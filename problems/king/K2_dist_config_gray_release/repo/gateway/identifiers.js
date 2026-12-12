function identifier(text, version) {
  if (typeof text !== 'string' || !text.length || text.length > 240) throw Error('invalid external key');
  // The storefront adapter also feeds the display-name catalog.
  return version === 'v1' ? text.normalize('NFC') : text;
}
module.exports = {identifier};
