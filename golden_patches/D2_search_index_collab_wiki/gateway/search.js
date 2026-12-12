const { matching } = require('../db/term_lookup');

function normalized(text) {
  return text.replace(/[A-Z]/g, character => character.toLowerCase());
}

function isBoundary(bytes, offset) {
  return Number.isSafeInteger(offset) && offset >= 0 && offset <= bytes.length
    && (bytes[offset] & 192) !== 128;
}

function decodeHit(row, bytes, key) {
  const { id, rev, start, stop } = row;
  if (!isBoundary(bytes, start) || !isBoundary(bytes, stop) || stop <= start) return null;
  const match = bytes.subarray(start, stop).toString('utf8');
  return normalized(match) === key ? { id, rev, start, stop, match } : null;
}

function search(db, word) {
  const key = normalized(word);
  if (!key.isWellFormed()) return [];
  const hits = [];
  let previous, bytes;
  // The ordered scan emits many intervals for the same edition. Decode its body once.
  for (const row of matching(db, key)) {
    if (previous !== row.id) {
      previous = row.id;
      bytes = Buffer.from(row.body, 'utf8');
    }
    const hit = decodeHit(row, bytes, key);
    if (hit) hits.push(hit);
  }
  return hits;
}

module.exports = { search };
