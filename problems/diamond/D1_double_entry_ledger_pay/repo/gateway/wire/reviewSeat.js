const {InputError} = require('../validation');
const old = new Map([['watch', 'carry'], ['accept', 'ack']]);

function seat(value, legacy) {
  const result = legacy && typeof value === 'string' ? old.get(value.toLowerCase()) : value;
  if (result !== 'ack' && result !== 'carry') throw new InputError();
  return result;
}
module.exports = {seat};
