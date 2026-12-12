function reference(value) {
  if (typeof value !== 'string' || value.length < 1 || Array.from(value).length > 128 || /[\u0000-\u001f]/.test(value)) {
    throw new Error('invalid closeout reference');
  }
  return value;
}
module.exports = {reference};
