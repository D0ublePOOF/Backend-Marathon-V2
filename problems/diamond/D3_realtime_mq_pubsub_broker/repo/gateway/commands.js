const {text, InputError} = require('./validation');
const {instant, span} = require('./clock');
const {segments} = require('./routing/topics');
const {payload} = require('./payload');
const {lineprinter} = require('./partners/lineprinter');
const {fromShiftSheet} = require('./partners/shiftSheet');
const {readBatch} = require('./handover/batch');
const {readSweep} = require('./handover/sweep');
const {parsers} = require('./classification/entrypoints');

function decode(raw) {
  const relief = require('./relief/paper');
  if (relief.operations.has(raw.op)) return relief.packet(raw);
  const checkpoints = require('./checkpoint/request');
  if (checkpoints.operations.has(raw.op)) return checkpoints.request(raw);
  const specialized = parsers.get(raw.op);
  if (specialized) return specialized(raw);
  if (raw.op === 'shiftReturn') return readBatch(fromShiftSheet(raw));
  if (raw.op === 'settleBatch') return readBatch(raw);
  if (raw.op === 'sweepPlan' || raw.op === 'sweepCommit') return readSweep(raw);
  const r = raw.op === 'legacySend' ? lineprinter(raw) : raw;
  if (r.op === 'health') return {op:r.op};
  const lane = text(r.lane);
  switch (r.op) {
    case 'subscribe': return {op:r.op, lane, group:text(r.group), pattern:segments(r.pattern, true)};
    case 'publish': return {op:r.op, lane, key:text(r.key), topic:segments(r.topic, false), wire:payload(r.body)};
    case 'claim': return {op:r.op, lane, group:text(r.group), owner:text(r.owner),
                          now:instant(r.now), lease:span(r.lease)};
    case 'ack':
    case 'nack':
      return {op:r.op, lane, group:text(r.group), owner:text(r.owner), key:text(r.key),
              token:text(r.token), now:instant(r.now)};
    case 'redrive':
    case 'inspect':
      return {op:r.op, lane, group:text(r.group), key:text(r.key)};
    case 'report': return {op:r.op, lane, name:text(r.name)};
    default: throw new InputError();
  }
}
module.exports = {decode};
