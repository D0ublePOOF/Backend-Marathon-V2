const {InputError, text} = require('../validation');

function readEntries(values, limit, convert) {
  if (!Array.isArray(values) || values.length === 0 || values.length > limit) throw new InputError();
  const keys = new Set();
  return values.map(value => {
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new InputError();
    const key = text(value.key);
    if (keys.has(key)) throw new InputError();
    keys.add(key);
    return convert(value, key);
  });
}
module.exports = {readEntries};
