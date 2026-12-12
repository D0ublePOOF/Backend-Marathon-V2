const { fields, empty, accumulate } = require('./fields');
const { width } = require('./store');

function period(rows) {
  const totals = rows.reduce(accumulate, empty());
  const failureRateBps = totals.admitted === 0 ? null : Math.floor(10000 * totals.failures / totals.admitted);
  return { start:rows[0]?.start ?? null, end:rows.length ? rows[rows.length-1].start + width : null,
           ...totals, failureRateBps };
}

function differences(before, current) {
  const delta = Object.fromEntries(fields.map(key => [key, current[key] - before[key]]));
  delta.failureRateBps = current.failureRateBps === null || before.failureRateBps === null
    ? null : current.failureRateBps - before.failureRateBps;
  return delta;
}
module.exports = { period, differences };
