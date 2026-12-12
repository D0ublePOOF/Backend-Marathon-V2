function expiresAt(value) {
  if (value == null || value === '') return null;
  const n = Number(value);
  if (!Number.isSafeInteger(n) || n < 0) throw new Error('invalid_expiry');
  return n;
}
module.exports = { expiresAt };

