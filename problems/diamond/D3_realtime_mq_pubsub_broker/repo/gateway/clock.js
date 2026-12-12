const {InputError} = require('./validation');
function instant(value) {
  if (!Number.isSafeInteger(value) || value < 0 || value > 4000000000000) throw new InputError();
  return value;
}
function span(value) {
  if (!Number.isSafeInteger(value) || value < 1 || value > 3600000) throw new InputError();
  return value;
}
module.exports = {instant, span};
