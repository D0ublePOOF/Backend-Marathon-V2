const {text} = require('../validation');
const {publication} = require('./send');
const {schedule} = require('./priority');
const shift = require('./shiftIntake');
const {terminalRenew,shiftBundle} = require('./terminalShift');
const {controls} = require('./supply');
const {leaseScope, sequence, claim, settle, redrive} = require('./workerPacket');

const parsers = new Map([
  ...controls,
  ['priorityRenew', shift.renew],
  ['priorityOffer', shift.propose],
  ['priorityAccept', shift.accept],
  ['priorityCancelOffer', shift.withdraw],
  ['priorityLeaseInfo', shift.info],
  ['priorityAudit', shift.audit],
  ['priorityRenewTape', terminalRenew],
  ['priorityShiftBatch', shiftBundle],
  ['priorityPublish', publication],
  ['priorityTape', publication],
  ['priorityClaim', claim],
  ['prioritySettle', settle],
  ['priorityRedrive', redrive],
  ['priorityInspect', raw => ({op:raw.op, ...leaseScope(raw), key:text(raw.key)})],
  ['priorityPolicy', raw => ({op:raw.op, ...leaseScope(raw)})],
  ['priorityConfigure', raw => ({op:raw.op, ...leaseScope(raw), edition:sequence(raw.edition), schedule:schedule(raw.schedule)})],
]);

module.exports = {parsers};
