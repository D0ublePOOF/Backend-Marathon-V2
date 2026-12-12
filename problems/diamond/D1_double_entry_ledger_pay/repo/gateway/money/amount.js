const {InputError} = require('../validation');
const MAX_CENTS = 999999999999999999n;
function minor(value) {
  if (typeof value !== 'string' || !/^\d{1,18}$/.test(value) || BigInt(value) > MAX_CENTS) {
    throw new InputError();
  }
  // Statement exports use normalized cents throughout the batch.
  return BigInt(value).toString();
}

function major(value) {
  if (typeof value !== 'string' || !/^\d{1,16}(?:\.\d{1,2})?$/.test(value)) {
    throw new InputError();
  }
  const [whole, fraction = ''] = value.split('.');
  return (BigInt(whole) * 100n + BigInt(fraction.padEnd(2, '0'))).toString();
}
module.exports = {minor, major};
