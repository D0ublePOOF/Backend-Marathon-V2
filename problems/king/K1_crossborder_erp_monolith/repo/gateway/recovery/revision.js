function assertRevision(v) {
  if (!Number.isSafeInteger(v) || v < 0) throw new Error('invalid recovery revision');
  return v;
}
module.exports = {assertRevision};
