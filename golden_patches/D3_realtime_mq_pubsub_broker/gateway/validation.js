class InputError extends Error {}
function text(value) {
  if (typeof value !== 'string' || !value.length || value.length > 160 || !value.isWellFormed()) throw new InputError();
  return value;
}
module.exports = {InputError, text};
