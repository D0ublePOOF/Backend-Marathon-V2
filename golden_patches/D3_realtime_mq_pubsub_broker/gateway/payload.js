const {InputError} = require('./validation');

function canonical(item) {
  if (item === null || typeof item === 'boolean') return item;
  if (typeof item === 'number' && Number.isSafeInteger(item)) return item;
  if (typeof item === 'string' && item.isWellFormed()) return item;
  if (Array.isArray(item)) return item.map(canonical);
  if (item && typeof item === 'object') {
    const pairs = Object.keys(item).sort().map(key => {
      if (!key.isWellFormed()) throw new InputError();
      return [key, canonical(item[key])];
    });
    return Object.fromEntries(pairs);
  }
  throw new InputError();
}

function payload(value) {
  return JSON.stringify(canonical(value));
}

module.exports = {payload};
