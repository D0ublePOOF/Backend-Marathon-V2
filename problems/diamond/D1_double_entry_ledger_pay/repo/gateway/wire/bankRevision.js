const {InputError} = require('../validation');

function canonical(value) {
  if (typeof value !== 'string' || !/^\d{1,19}$/.test(value)) throw new InputError();
  const current = BigInt(value);
  if (current > 9223372036854775807n) throw new InputError();
  return current.toString();
}
module.exports = {canonical};
