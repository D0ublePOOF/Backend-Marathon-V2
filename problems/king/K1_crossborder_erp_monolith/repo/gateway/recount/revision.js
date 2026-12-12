function revision(value) {
  if (!Number.isSafeInteger(value) || value < 0) throw new Error('invalid recount revision');
  return value;
}
module.exports = {revision};
