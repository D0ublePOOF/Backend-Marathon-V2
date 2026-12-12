const {InputError, text} = require('../validation');
const {instant, span} = require('../clock');
const {leaseScope, sequence} = require('./workerPacket');

function base(raw) {
  return {op:raw.op, ...leaseScope(raw), key:text(raw.key), version:sequence(raw.version),
    now:instant(raw.now), receipt:text(raw.receipt), worker:text(raw.worker), operation:text(raw.operation)};
}

function renew(raw) { return {...base(raw), lease:span(raw.lease)}; }
function accept(raw) { return {...base(raw), lease:span(raw.lease)}; }
function propose(raw) { return {...base(raw), recipient:text(raw.recipient), window:span(raw.window)}; }
function withdraw(raw) { return base(raw); }
function info(raw) { return {op:raw.op, ...leaseScope(raw), key:text(raw.key)}; }
function audit(raw) {
  if (!Number.isSafeInteger(raw.count) || raw.count < 1 || raw.count > 32) throw new InputError();
  return {op:raw.op, ...leaseScope(raw), key:raw.key == null ? null : text(raw.key),
    after:sequence(raw.after), count:raw.count};
}

module.exports = {renew, accept, propose, withdraw, info, audit};
