const {InputError, text} = require('../validation');
const {instant} = require('../clock');
const {readEntries} = require('./entries');

function readSweep(value) {
  const lane = text(value.lane);
  const group = text(value.group);
  const now = instant(value.now);
  if (value.op === 'sweepPlan') return {op:value.op, lane, group, now};
  const entries = readEntries(value.entries, 30, (entry, key) => {
    if (!Number.isSafeInteger(entry.generation) || entry.generation < 0) throw new InputError();
    if (!Number.isSafeInteger(entry.attempt) || entry.attempt < 1 || entry.attempt > 3) throw new InputError();
    return {key, token:text(entry.token), generation:entry.generation,
      attempt:entry.attempt, until:instant(entry.until)};
  });
  return {op:value.op, lane, group, now, entries};
}
module.exports = {readSweep};
