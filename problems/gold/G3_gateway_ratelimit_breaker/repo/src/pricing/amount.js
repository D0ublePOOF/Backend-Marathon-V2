function positiveUnits(value, field) {
  if (!Number.isSafeInteger(value) || value < 1 || value > 1000000) {
    throw new TypeError(`invalid units for ${field}`);
  }
  return value;
}
module.exports = { positiveUnits };
