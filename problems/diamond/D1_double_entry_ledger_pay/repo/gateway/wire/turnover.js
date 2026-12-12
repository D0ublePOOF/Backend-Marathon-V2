const { text, InputError } = require('../validation');

function turnover(raw) {
  const old = raw.op === 'legacyAccountTurnover';
  const after = raw[old ? 'since' : 'after'] ?? '0';
  const limit = raw[old ? 'rows' : 'limit'] ?? 25;
  const side = old ? { both: 'all', credit: 'in', debit: 'out' }[raw.side ?? 'both'] : raw.direction ?? 'all';
  if (typeof after !== 'string' || !/^[0-9]{1,32}$/.test(after) || BigInt(after) > 9223372036854775807n ||
      !Number.isSafeInteger(limit) || limit < 1 || limit > 50 || !['all','in','out'].includes(side)) throw new InputError();
  return { op:'closingTurnover', batch:text(raw[old ? 'sheet' : 'batch']), account:text(raw[old ? 'customer' : 'account']),
    after:BigInt(after).toString(), limit, direction:side };
}
module.exports = { turnover };
