const {InputError} = require('../validation');

function evidence(value) {
  if (value === undefined) return '';
  if (typeof value !== 'string' || Array.from(value).length > 600) throw new InputError();
  return value;
}
module.exports = {evidence};
