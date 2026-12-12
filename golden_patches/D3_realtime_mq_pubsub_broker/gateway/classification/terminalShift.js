const {InputError, text} = require('../validation');
const {text: checkedText} = require('../validation');
const shift = require('./shiftIntake');
const {renew} = shift;

function decimal(value) {
  if (typeof value !== 'string' || !/^\d{1,16}$/.test(value)) throw new InputError();
  const parsed = Number(value);
  if (!Number.isSafeInteger(parsed)) throw new InputError();
  return parsed;
}

function terminalRenew(command) {
  const operation = text(command.ticket);
  const receipt = text(command.voucher);
  return renew({op:'priorityRenew', lane:command.channel, group:command.station, key:command.package,
    version:decimal(command.serial), now:decimal(command.time), receipt,
    worker:command.driver, operation, lease:decimal(command.window)});
}

const transitions = new Map([
  ['renew', {op:'priorityRenew', parse:shift.renew}],
  ['offer', {op:'priorityOffer', parse:shift.propose}],
  ['accept', {op:'priorityAccept', parse:shift.accept}],
  ['cancel', {op:'priorityCancelOffer', parse:shift.withdraw}],
]);

function bundleEntry(header, entry, seen) {
  if (!entry || typeof entry !== 'object' || Array.isArray(entry)) throw new InputError();
  const transition = transitions.get(entry.action);
  if (!transition) throw new InputError();
  const key = checkedText(entry.key);
  if (seen.has(key)) throw new InputError();
  seen.add(key);
  // Keep the signer, identity and business clock from the sheet header. A line cannot move the transaction.
  return transition.parse({...header, op:transition.op, key,
    receipt:entry.receipt, version:entry.version, lease:entry.lease,
    recipient:entry.recipient, window:entry.window});
}

function shiftBundle(command) {
  const {entries} = command;
  if (!Array.isArray(entries) || entries.length < 1 || entries.length > 12) throw new InputError();
  const header = {lane:checkedText(command.lane),group:checkedText(command.group),
    operation:checkedText(command.operation),worker:checkedText(command.worker),now:command.now};
  const seen = new Set();
  const records = entries.map(entry => bundleEntry(header, entry, seen));
  return {op:'priorityShiftBatch', ...header, entries:records};
}

module.exports = {terminalRenew,shiftBundle};
