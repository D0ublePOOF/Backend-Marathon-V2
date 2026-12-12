function units(value) {
  if (typeof value !== 'string' || !/^\d{1,19}$/.test(value)) throw new Error('invalid observed stock');
  const parsed = BigInt(value);
  if (parsed > 9223372036854775807n) throw new Error('invalid observed stock');
  return parsed.toString();
}
module.exports = {units};
