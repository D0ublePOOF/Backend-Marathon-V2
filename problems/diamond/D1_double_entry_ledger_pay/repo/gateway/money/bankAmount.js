const {InputError} = require('../validation');
const {minor, major} = require('./amount');
const ceiling = 999999999999999999n;

function bankAmount(value, legacy) {
  const units = legacy ? major(value) : minor(value);
  const exact = BigInt(units);
  if (exact < 0n || exact > ceiling) throw new InputError();
  return exact.toString();
}
module.exports = {bankAmount};
