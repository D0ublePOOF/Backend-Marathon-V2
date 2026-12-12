function instant(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) throw new Error('expected UTC publication date');
  const ms = Date.parse(value + 'T00:00:00.000Z');
  if (!Number.isFinite(ms) || new Date(ms).toISOString().slice(0, 10) !== value) throw new Error('invalid UTC date');
  return ms;
}
function contains(start, end, now) { return now >= start && now < end; }
module.exports = { instant, contains };
