function code(value) {
  if (typeof value !== 'string' || value.length < 1 || value.length > 128 || /[\u0000-\u001f]/.test(value)) {
    throw new Error('invalid count identifier');
  }
  return value;
}
module.exports = {code};
