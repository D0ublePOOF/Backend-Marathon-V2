const {InputError, text} = require('../validation');
const {instant} = require('../clock');
const {readEntries} = require('./entries');

function readBatch(value) {
  const lane = text(value.lane);
  const group = text(value.group);
  const batch = text(value.batch);
  const owner = text(value.owner);
  const now = instant(value.now);
  const entries = readEntries(value.entries, 30, (entry, key) => {
    if (entry.op !== 'ack' && entry.op !== 'nack') throw new InputError();
    return {key, token: text(entry.token), op: entry.op};
  });
  return {op:'settleBatch', lane, group, batch, owner, now, entries};
}
module.exports = {readBatch};
