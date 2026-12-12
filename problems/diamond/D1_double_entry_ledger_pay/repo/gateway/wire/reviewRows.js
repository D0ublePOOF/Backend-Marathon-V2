const {InputError, text} = require('../validation');
const {seat} = require('./reviewSeat');

function normalizeRows(value, legacy) {
  if (!Array.isArray(value) || value.length === 0 || value.length > 512) throw new InputError();
  return value.map(row => {
    if (!row || typeof row !== 'object' || Array.isArray(row)) throw new InputError();
    return {account:text(row[legacy ? 'wallet' : 'account']), result:seat(row[legacy ? 'seal' : 'result'], legacy)};
  });
}
module.exports = {normalizeRows};
