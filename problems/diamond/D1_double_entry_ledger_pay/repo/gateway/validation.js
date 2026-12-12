class InputError extends Error {}
function text(value, limit = 160) {
  if (typeof value !== 'string' || !value.length || value.length > limit) throw new InputError();
  return value;
}
module.exports = {InputError, text};
