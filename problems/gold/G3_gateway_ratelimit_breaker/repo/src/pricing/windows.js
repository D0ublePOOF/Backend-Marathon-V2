const { instant, contains } = require('./effective');
function window(record, service) {
  if (record.service !== service || typeof record.edition !== 'string') throw new Error(`invalid publication for ${service}`);
  const start = instant(record.from);
  const end = instant(record.until);
  if (end <= start) throw new Error(`invalid publication interval for ${service}`);
  return Object.freeze({ edition: record.edition, active: now => contains(start, end, now) });
}
module.exports = { window };
