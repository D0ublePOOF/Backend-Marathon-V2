function tally(rows) {
  const totals = { ready: 0, expired: 0, missing: 0 };
  for (const row of rows) totals[row.state] += 1;
  return totals;
}
module.exports = { tally };
