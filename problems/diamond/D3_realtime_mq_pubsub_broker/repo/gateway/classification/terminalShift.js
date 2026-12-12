const {InputError} = require('../validation');
const {text: checkedText} = require('../validation');
const shift = require('./shiftIntake');
const {renew} = shift;

function receipt(text) {
  if (typeof text !== 'string') throw new InputError();
  return text.split('/')[0];
}

function terminalRenew(command) {
  return renew({op:'priorityRenew', lane:command.channel, group:command.station, key:command.package,
    version:Number(command.serial), now:Number(command.time), receipt:receipt(command.voucher),
    worker:command.driver, operation:command.ticket, lease:Number(command.window)});
}

function shiftBundle(command) {
  if (!Array.isArray(command.entries)) throw new InputError();
  const records = command.entries.map(entry => {
    const parse = entry.action === 'renew' ? shift.renew : entry.action === 'offer' ? shift.propose
      : entry.action === 'accept' ? shift.accept : shift.withdraw;
    const op = {renew:'priorityRenew',offer:'priorityOffer',accept:'priorityAccept',cancel:'priorityCancelOffer'}[entry.action];
    return parse({...command, ...entry, op});
  });
  return {op:command.op,lane:checkedText(command.lane),group:checkedText(command.group),
    operation:checkedText(command.operation),entries:records};
}

module.exports = {terminalRenew,shiftBundle};
