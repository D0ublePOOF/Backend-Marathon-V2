function identifier(value, version) {
  if (typeof value !== 'string') throw Error('document number must be a string');
  if (!value || value.length > 128) throw Error('invalid document number');
  // The 2019 carrier feed sends both numeric references and formatted references.
  return value;
}
module.exports = {identifier};
