const {InputError, text} = require('../validation');

function page(raw) {
  if (raw.op === 'closingVoucher') return {op:raw.op, batch:text(raw.batch), ref:text(raw.ref)};
  const old = raw.op === 'legacyClosingLedger';
  const batch = text(raw[old ? 'sheet' : 'batch']);
  const value = raw[old ? 'max' : 'limit'] ?? 25;
  if (!Number.isInteger(value) || value < 1 || value > 100) throw new InputError();
  const token = raw[old ? 'cursor' : 'after'];
  return {op:'closingLedger', batch, limit:value, after:token == null ? null : text(token, 1024)};
}
module.exports = {page};
