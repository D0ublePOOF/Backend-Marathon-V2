function normalizeRate(value) {
  if (typeof value !== 'string' || !/^\d{1,17}(?:\.\d{1,8})?$/.test(value)) throw new Error('invalid closeout rate');
  return value;
}
module.exports = {normalizeRate};
