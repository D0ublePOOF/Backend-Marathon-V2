function shiftNumber(text) {
  if (typeof text !== 'string' || !/^[0-9]+$/.test(text)) return null;
  const shift = Number(text);
  return Number.isSafeInteger(shift) && shift <= 2147483647 ? shift : null;
}
module.exports = { shiftNumber };
