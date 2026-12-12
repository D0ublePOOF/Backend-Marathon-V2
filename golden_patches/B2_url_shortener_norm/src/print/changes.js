const { displayCode, lookupKey } = require('../domain/alias');
const { inspectCard } = require('../reports/editions');
const { printRow } = require('./rows');

function slots(book, sheet, at) {
  if (!Array.isArray(sheet)) throw new Error('invalid_sheet');
  const result = new Map();
  for (const item of sheet) {
    if (!item || typeof item.slot !== 'string' || typeof item.code !== 'string') throw new Error('invalid_slot');
    const slot = item.slot.trim();
    if (!slot || result.has(slot)) throw new Error('invalid_slot');
    const code = displayCode(item.code);
    result.set(slot, printRow(code, inspectCard(book, lookupKey(code), at)));
  }
  return result;
}

function changes(book, packet, clock) {
  const at = Object.hasOwn(packet, 'as_of') ? packet.as_of : clock();
  if (!Number.isSafeInteger(at)) throw new Error('invalid_time');
  const before = slots(book, packet.before, at);
  const after = slots(book, packet.after, at);
  const rows = [];
  for (const slot of new Set([...before.keys(), ...after.keys()])) {
    const prior = before.get(slot);
    const next = after.get(slot);
    let action;
    if (!next) action = 'drop';
    else if (next.state !== 'ready') action = 'hold';
    else if (!prior) action = 'add';
    else if (prior.state !== 'ready' || prior.target !== next.target) action = 'replace';
    if (action) rows.push({ slot, action });
  }
  return { rows };
}
module.exports = { changes };
