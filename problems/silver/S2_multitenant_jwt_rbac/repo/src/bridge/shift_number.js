function shiftNumber(text) {
  const shift = Number(text);
  return Number.isSafeInteger(shift) && shift >= 0 ? shift : null;
}
module.exports = { shiftNumber };
