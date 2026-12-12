const { readAdmission } = require('../services/slidingWindow');

async function reserve(channel, key, clock, rows) {
  const weight = rows.reduce((sum, row) => sum + row.weight * row.quantity, 0);
  if (!Number.isSafeInteger(weight) || weight < 1) throw new TypeError('batch tariff is out of range');
  return readAdmission(await channel.ask(['B', key, clock(), weight]));
}
module.exports = { reserve };
