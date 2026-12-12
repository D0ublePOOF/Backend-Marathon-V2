const {InputError, text} = require('../validation');
const {instant, span} = require('../clock');

function leaseScope(raw) {
  return { lane:text(raw.lane), group:text(raw.group) };
}

function sequence(value) {
  if (!Number.isSafeInteger(value) || value < 0) throw new InputError();
  return value;
}

function assigned(raw) {
  return { ...leaseScope(raw), now:instant(raw.now), worker:text(raw.worker) };
}

function claim(raw) {
  if (!Number.isSafeInteger(raw.count) || raw.count < 1 || raw.count > 12) throw new InputError();
  return { op:raw.op, ...assigned(raw), count:raw.count, lease:span(raw.lease) };
}

function settle(raw) {
  if (!['delivered','retry'].includes(raw.result)) throw new InputError();
  const delay = raw.result === 'retry' ? (raw.delay === 0 ? 0 : span(raw.delay)) : 0;
  if (raw.result === 'delivered' && raw.delay !== undefined && raw.delay !== 0) throw new InputError();
  return { op:raw.op, ...assigned(raw), key:text(raw.key), receipt:text(raw.receipt), result:raw.result, delay };
}

function redrive(raw) {
  return { op:raw.op, ...leaseScope(raw), key:text(raw.key), now:instant(raw.now), generation:sequence(raw.generation) };
}

module.exports = {leaseScope, sequence, claim, settle, redrive};
