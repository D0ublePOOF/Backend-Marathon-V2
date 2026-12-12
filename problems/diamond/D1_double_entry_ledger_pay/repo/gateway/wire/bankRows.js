const {text, InputError} = require('../validation');

function rowsFrom(raw, legacy, amount) {
  const source = raw[legacy ? 'slips' : 'rows'];
  if (!Array.isArray(source) || source.length > 256) throw new InputError();
  return source.map(row => {
    if (!row || typeof row !== 'object' || Array.isArray(row)) throw new InputError();
    return {
      account:text(row[legacy ? 'wallet' : 'account']),
      balance:amount(row[legacy ? 'yuan' : 'balance'], legacy),
    };
  });
}
module.exports = {rowsFrom};
