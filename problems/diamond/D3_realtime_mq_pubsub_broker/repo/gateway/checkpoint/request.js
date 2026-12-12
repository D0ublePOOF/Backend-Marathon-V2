const { text, InputError } = require('../validation');
const { instant } = require('../clock');
const { paging } = require('./paging');
const { translate } = require('./legacy');
const operations = new Set(['captureCheckpoint','readCheckpoint','pageCheckpoint','compareCheckpoints','listCheckpoints','legacyCheckpoint','legacyCheckpointPage']);

function request(raw) {
  const value = translate(raw);
  const packet = { op:value.op, lane:text(value.lane), group:text(value.group) };
  if (value.op === 'compareCheckpoints') return { ...packet, before:text(value.before), after:text(value.after) };
  if (value.op === 'listCheckpoints') return { ...packet, ...paging(value, false) };
  packet.mark = text(value.mark);
  if (value.op === 'captureCheckpoint') packet.now = instant(value.now);
  if (value.op === 'pageCheckpoint') Object.assign(packet, paging(value, true));
  return packet;
}
module.exports = { operations, request };
