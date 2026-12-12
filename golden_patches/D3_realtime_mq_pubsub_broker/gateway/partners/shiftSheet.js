const {InputError} = require('../validation');

function fromShiftSheet(sheet) {
  if (!Array.isArray(sheet.entries)) throw new InputError();
  return {
    lane: sheet.channel,
    group: sheet.station,
    batch: sheet.ticket,
    owner: sheet.driver,
    now: sheet.time,
    entries: sheet.entries.map(entry => {
      if (!entry || typeof entry !== 'object') throw new InputError();
      if (entry.result !== 'ok' && entry.result !== 'hold') throw new InputError();
      return {
        key: entry.column,
        token: entry.receipt,
        op: entry.result === 'ok' ? 'ack' : 'nack',
      };
    }),
  };
}
module.exports = {fromShiftSheet};
