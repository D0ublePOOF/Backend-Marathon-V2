const {InputError} = require('./validation');
function payload(value) {
  if (value === undefined) throw new InputError();
  return JSON.stringify(value);
}
module.exports = {payload};
